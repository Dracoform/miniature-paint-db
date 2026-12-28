# Miniature Paint Database
# Copyright (C) 2025 [Frank Rosellen]
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.


from flask import Flask, render_template, request, redirect, url_for, flash, session, abort, Response
import sqlite3
import config
import os
from werkzeug.utils import secure_filename
from markupsafe import escape
import uuid
import secrets
import hmac
from PIL import Image, UnidentifiedImageError
from flask import send_from_directory
from catalog_scanner import CatalogScanner
from catalog_importer import CatalogImporter

app = Flask(__name__)
app.config['SECRET_KEY'] = config.SECRET_KEY
app.config['MAX_CONTENT_LENGTH'] = config.MAX_CONTENT_LENGTH
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax')

@app.context_processor
def csrf_context():
    if 'csrf_token' not in session:
        session['csrf_token'] = secrets.token_urlsafe(32)
    return {'csrf_token': session['csrf_token']}

@app.before_request
def protect_requests():
    if request.endpoint == 'health':
        return
    if config.AUTH_PASSWORD:
        auth = request.authorization
        if not auth or not hmac.compare_digest(
            (auth.username or '').encode(), config.AUTH_USERNAME.encode()
        ) or not hmac.compare_digest(
            (auth.password or '').encode(), config.AUTH_PASSWORD.encode()
        ):
            return Response('Authentication required', 401,
                            {'WWW-Authenticate': 'Basic realm="PaintDB"'})
    if request.method == 'POST':
        token = session.get('csrf_token', '')
        supplied = request.form.get('csrf_token', '')
        if not token or not hmac.compare_digest(token.encode(), supplied.encode()):
            abort(400, 'Invalid CSRF token')

@app.get('/health')
def health():
    conn = get_db()
    try:
        conn.execute('SELECT id FROM game_systems LIMIT 1').fetchone()
    finally:
        conn.close()
    return {'status': 'ok'}


# Stelle sicher, dass alle Ordner existieren
config.ensure_directories()

def get_db():
    """Hilfsfunktion: Datenbank-Verbindung"""
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")  # Ermöglicht Zugriff per Spaltenname
    return conn


def quantities_from_form():
    try:
        values = tuple(int(request.form.get(key, 0)) for key in
                       ('quantity_owned', 'quantity_built', 'quantity_painted'))
    except (ValueError, TypeError):
        raise ValueError('Quantities must be whole numbers')
    if not 0 <= values[2] <= values[1] <= values[0] <= 2147483647:
        raise ValueError('Quantities must satisfy painted <= built <= owned')
    return values

def allowed_file(filename):
    """Prüft ob Dateiendung erlaubt ist"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in config.ALLOWED_EXTENSIONS

def save_uploaded_file(file, folder):
    """Speichert hochgeladene Datei mit eindeutigem Namen"""
    if file and allowed_file(file.filename):
        # Eindeutiger Dateiname: UUID + Original-Extension
        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = f"{uuid.uuid4().hex}.{ext}"
        filepath = os.path.join(folder, filename)
        try:
            expected = {'jpg': 'JPEG', 'jpeg': 'JPEG', 'png': 'PNG',
                        'gif': 'GIF', 'webp': 'WEBP'}[ext]
            with Image.open(file.stream) as image:
                if image.format != expected:
                    return None
                image.verify()
            file.stream.seek(0)
        except (OSError, ValueError, UnidentifiedImageError, Image.DecompressionBombError):
            return None
        file.save(filepath)
        return filename
    return None

@app.route('/')
def home():
    """Startseite - zeigt alle Game Systems mit Content-Badges"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Game Systems mit Anzahl Fraktionen
    cursor.execute('''
        SELECT 
            gs.id,
            gs.name,
            gs.icon,
            COUNT(DISTINCT f.id) as faction_count,
            COUNT(DISTINCT m.id) as model_count
        FROM game_systems gs
        LEFT JOIN alignments a ON gs.id = a.game_system_id
        LEFT JOIN factions f ON a.id = f.alignment_id
        LEFT JOIN models m ON f.id = m.faction_id
        WHERE gs.active = 1
        GROUP BY gs.id
        ORDER BY gs.name
    ''')
    
    game_systems = cursor.fetchall()
    conn.close()
    
    return render_template('home.html', game_systems=game_systems)

@app.route('/system/<int:system_id>')
def show_alignments(system_id):
    """Zeigt Alignments für ein Game System"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Game System Info
    cursor.execute('SELECT name, icon FROM game_systems WHERE id = ?', (system_id,))
    system = cursor.fetchone()
    
    if not system:
        flash('Spielsystem nicht gefunden', 'error')
        return redirect(url_for('home'))
    
    # Alignments mit Faction-Count
    cursor.execute('''
        SELECT 
            a.id,
            a.name,
            a.icon,
            COUNT(DISTINCT f.id) as faction_count,
            COUNT(DISTINCT m.id) as model_count
        FROM alignments a
        LEFT JOIN factions f ON a.id = f.alignment_id
        LEFT JOIN models m ON f.id = m.faction_id
        WHERE a.game_system_id = ?
        GROUP BY a.id
        ORDER BY a.display_order
    ''', (system_id,))
    
    alignments = cursor.fetchall()
    conn.close()
    
    breadcrumb = [
        {'name': 'Home', 'url': url_for('home')},
        {'name': system['name'], 'url': None}
    ]
    
    return render_template('alignments.html',
                         alignments=alignments,
                         system=system,
                         system_id=system_id,
                         breadcrumb=breadcrumb)

@app.route('/alignment/<int:alignment_id>')
def show_factions(alignment_id):
    """Zeigt Fraktionen für ein Alignment"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Alignment Info + Game System für Breadcrumb
    cursor.execute('''
        SELECT 
            a.id, a.name, a.icon,
            gs.id as system_id, gs.name as system_name, gs.icon as system_icon
        FROM alignments a
        JOIN game_systems gs ON a.game_system_id = gs.id
        WHERE a.id = ?
    ''', (alignment_id,))
    
    alignment = cursor.fetchone()
    
    if not alignment:
        flash('Kategorie nicht gefunden', 'error')
        return redirect(url_for('home'))
    
    # Fraktionen mit Model-Count
    cursor.execute('''
        SELECT 
            f.id,
            f.name,
            f.general_paint_scheme,
            f.scheme_photo_path,
            COUNT(m.id) as model_count,
            SUM(m.quantity_owned) as total_models,
            SUM(m.quantity_painted) as painted_models
        FROM factions f
        LEFT JOIN models m ON f.id = m.faction_id
        WHERE f.alignment_id = ?
        GROUP BY f.id
        ORDER BY f.name
    ''', (alignment_id,))
    
    factions = cursor.fetchall()
    conn.close()
    
    breadcrumb = [
        {'name': 'Home', 'url': url_for('home')},
        {'name': alignment['system_name'], 'url': url_for('show_alignments', system_id=alignment['system_id'])},
        {'name': alignment['name'], 'url': None}
    ]
    
    return render_template('factions.html',
                         factions=factions,
                         alignment=alignment,
                         breadcrumb=breadcrumb)

@app.route('/alignment/<int:alignment_id>/add_faction', methods=['GET', 'POST'])
def add_faction(alignment_id):
    """Neue Fraktion hinzufügen"""
    if request.method == 'POST':
        faction_name = request.form.get('name', '').strip()
        general_scheme = request.form.get('general_scheme', '').strip()
        
        if not faction_name:
            flash('Fraktionsname ist erforderlich', 'error')
            return redirect(url_for('show_factions', alignment_id=alignment_id))
        
        try:
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO factions (alignment_id, name, general_paint_scheme) VALUES (?, ?, ?)',
                (alignment_id, faction_name, general_scheme if general_scheme else None)
            )
            conn.commit()
            conn.close()
            
            flash(f'Fraktion "{faction_name}" erfolgreich angelegt!', 'success')
        except sqlite3.IntegrityError:
            flash(f'Fehler beim Anlegen der Fraktion', 'error')
        
        return redirect(url_for('show_factions', alignment_id=alignment_id))
    
    # GET: Formular anzeigen
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT a.name, a.icon, gs.name as system_name
        FROM alignments a
        JOIN game_systems gs ON a.game_system_id = gs.id
        WHERE a.id = ?
    ''', (alignment_id,))
    alignment = cursor.fetchone()
    conn.close()
    
    if not alignment:
        flash('Kategorie nicht gefunden', 'error')
        return redirect(url_for('home'))
    
    return render_template('add_faction.html',
                         alignment=alignment,
                         alignment_id=alignment_id)
@app.route('/faction/<int:faction_id>')
def show_models(faction_id):
    """Zeigt alle Modelle einer Fraktion (gruppiert nach Kategorie)"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Faction Info + Breadcrumb-Daten
    cursor.execute('''
        SELECT 
            f.id, f.name, f.general_paint_scheme,
            a.id as alignment_id, a.name as alignment_name,
            gs.id as system_id, gs.name as system_name
        FROM factions f
        JOIN alignments a ON f.alignment_id = a.id
        JOIN game_systems gs ON a.game_system_id = gs.id
        WHERE f.id = ?
    ''', (faction_id,))
    
    faction = cursor.fetchone()
    
    if not faction:
        flash('Fraktion nicht gefunden', 'error')
        return redirect(url_for('home'))
    
    # SCHRITT 1: Hole alle Kategorien für dieses Game System
    cursor.execute('''
        SELECT id, name, icon, display_order
        FROM model_categories
        WHERE game_system_id = ?
        ORDER BY display_order
    ''', (faction['system_id'],))
    
    categories = cursor.fetchall()
    
# SCHRITT 2: Hole alle Modelle für diese Fraktion (intelligente Sortierung)
    cursor.execute('''
        SELECT 
            m.id,
            m.name,
            m.category_id,
            m.quantity_owned,
            m.quantity_built,
            m.quantity_painted,
            (SELECT photo_path FROM model_photos WHERE model_id = m.id AND is_primary = 1 LIMIT 1) as primary_photo,
            (SELECT COUNT(*) FROM model_photos WHERE model_id = m.id) as photo_count
        FROM models m
        WHERE m.faction_id = ?
        ORDER BY 
            CASE 
                WHEN m.quantity_owned > 0 OR 
                     (SELECT COUNT(*) FROM model_photos WHERE model_id = m.id) > 0 OR
                     m.paint_recipe IS NOT NULL
                THEN 0 
                ELSE 1 
            END,
            m.name ASC
    ''', (faction_id,))

    
    models = cursor.fetchall()
    conn.close()
    
    # SCHRITT 3: Gruppiere Modelle nach Kategorie (in Python, nicht SQL)
    models_by_category = {}
    
    # Initialisiere alle Kategorien (auch leere)
    for cat in categories:
        models_by_category[cat['id']] = {
            'id': cat['id'],
            'name': cat['name'],
            'icon': cat['icon'],
            'models': []
        }
    
    models_by_category[None] = {'id': None, 'name': 'Uncategorized', 'icon': '', 'models': []}
    # Füge Modelle zu ihren Kategorien hinzu
    for model in models:
     cat_id = model['category_id'] if model['category_id'] in models_by_category else None
     if cat_id in models_by_category:
        models_by_category[cat_id]['models'].append({
            'id': model['id'],
            'name': model['name'],
            'quantity_owned': model['quantity_owned'],
            'quantity_built': model['quantity_built'],
            'quantity_painted': model['quantity_painted'],
            'photo_count': model['photo_count'],
            'primary_photo': model['primary_photo']  # ← NEU!
        })

    
    breadcrumb = [
        {'name': 'Home', 'url': url_for('home')},
        {'name': faction['system_name'], 'url': url_for('show_alignments', system_id=faction['system_id'])},
        {'name': faction['alignment_name'], 'url': url_for('show_factions', alignment_id=faction['alignment_id'])},
        {'name': faction['name'], 'url': None}
    ]
    
    return render_template('models.html',
                         faction=faction,
                         models_by_category=models_by_category,
                         breadcrumb=breadcrumb)
@app.route('/faction/<int:faction_id>/add_model', methods=['GET', 'POST'])
def add_model(faction_id):
    """Neues Modell hinzufügen"""
    conn = get_db()
    cursor = conn.cursor()
    
    if request.method == 'POST':
        model_name = request.form.get('name', '').strip()
        category_id = request.form.get('category_id')
        try:
            quantity_owned, quantity_built, quantity_painted = quantities_from_form()
        except ValueError as exc:
            flash(str(exc), 'error')
            conn.close()
            return redirect(url_for('add_model', faction_id=faction_id))
        notes = request.form.get('notes', '').strip()
        
        if not model_name:
            flash('Modellname ist erforderlich', 'error')
            conn.close()
            return redirect(url_for('add_model', faction_id=faction_id))
        
        try:
            # Modell in DB einfügen
            cursor.execute('''
                INSERT INTO models 
                (faction_id, name, category_id, quantity_owned, quantity_built, quantity_painted, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (faction_id, model_name, category_id if category_id else None, 
                  quantity_owned, quantity_built, quantity_painted, notes if notes else None))
            
            model_id = cursor.lastrowid  # ID des gerade eingefügten Modells
            
            # Photo-Upload (falls vorhanden)
            if 'photo' in request.files:
                file = request.files['photo']
                if file.filename:  # Nur wenn tatsächlich eine Datei ausgewählt wurde
                    filename = save_uploaded_file(file, config.UPLOAD_MODELS)
                    if filename:
                        # Photo in DB eintragen
                        photo_path = f"models/{filename}"
                        cursor.execute('''
                            INSERT INTO model_photos (model_id, photo_path, is_primary)
                            VALUES (?, ?, 1)
                        ''', (model_id, photo_path))
                        flash(f'Modell "{model_name}" mit Foto erfolgreich angelegt!', 'success')
                    else:
                        flash(f'Modell "{model_name}" angelegt, aber Foto-Format nicht unterstützt', 'error')
                else:
                    flash(f'Modell "{model_name}" erfolgreich angelegt!', 'success')
            else:
                flash(f'Modell "{model_name}" erfolgreich angelegt!', 'success')
            
            conn.commit()
            conn.close()
            return redirect(url_for('show_models', faction_id=faction_id))
            
        except Exception as e:
            conn.close()
            flash(f'Fehler beim Anlegen: {str(e)}', 'error')
            return redirect(url_for('add_model', faction_id=faction_id))
    
    # GET: Formular anzeigen
    cursor.execute('''
        SELECT 
            f.id, f.name,
            a.name as alignment_name,
            gs.id as system_id, gs.name as system_name
        FROM factions f
        JOIN alignments a ON f.alignment_id = a.id
        JOIN game_systems gs ON a.game_system_id = gs.id
        WHERE f.id = ?
    ''', (faction_id,))
    
    faction = cursor.fetchone()
    
    if not faction:
        conn.close()
        flash('Fraktion nicht gefunden', 'error')
        return redirect(url_for('home'))
    
    # Hole passende Categories für dieses Game System
    cursor.execute('''
        SELECT id, name, icon
        FROM model_categories
        WHERE game_system_id = ?
        ORDER BY display_order
    ''', (faction['system_id'],))
    
    categories = cursor.fetchall()
    conn.close()
    
    return render_template('add_model.html',
                         faction=faction,
                         categories=categories,
                         faction_id=faction_id)

@app.route('/debug/faction/<int:faction_id>')
def debug_faction(faction_id):
    """DEBUG: Zeigt rohe Daten aus der Datenbank"""
    if not config.DEBUG:
        abort(404)
    conn = get_db()
    cursor = conn.cursor()
    
    # Faction Info
    cursor.execute('SELECT * FROM factions WHERE id = ?', (faction_id,))
    faction = cursor.fetchone()
    
    # System ID
    cursor.execute('''
        SELECT gs.id, gs.name 
        FROM factions f
        JOIN alignments a ON f.alignment_id = a.id
        JOIN game_systems gs ON a.game_system_id = gs.id
        WHERE f.id = ?
    ''', (faction_id,))
    system = cursor.fetchone()
    if not faction or not system:
        conn.close()
        abort(404)
    
    # Categories
    cursor.execute('''
        SELECT * FROM model_categories WHERE game_system_id = ?
    ''', (system['id'],))
    categories = cursor.fetchall()
    
    # Models
    cursor.execute('''
        SELECT * FROM models WHERE faction_id = ?
    ''', (faction_id,))
    models = cursor.fetchall()
    
    conn.close()
    
    output = "<html><body style='background:#1a1a1a;color:#fff;font-family:monospace;padding:20px;'>"
    output += "<h1>DEBUG OUTPUT</h1>"
    
    output += "<h2>Faction:</h2>"
    output += f"<pre>{escape(dict(faction))}</pre>"
    
    output += "<h2>System:</h2>"
    output += f"<pre>{escape(dict(system))}</pre>"
    
    output += "<h2>Categories:</h2>"
    for cat in categories:
        output += f"<pre>{escape(dict(cat))}</pre>"
    
    output += "<h2>Models:</h2>"
    if models:
        for model in models:
            output += f"<pre>{escape(dict(model))}</pre>"
    else:
        output += "<p style='color:red;'>NO MODELS FOUND!</p>"
    
    output += "</body></html>"
    return output

@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    """Liefert hochgeladene Dateien aus"""
    return send_from_directory(config.UPLOAD_DIR, filename)
@app.route('/model/<int:model_id>')
def show_model_detail(model_id):
    """Detail-Ansicht eines Modells"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Model Info
    cursor.execute('''
        SELECT 
            m.*,
            f.id as faction_id,
            f.name as faction_name,
            a.id as alignment_id,
            a.name as alignment_name,
            gs.id as system_id,
            gs.name as system_name,
            mc.name as category_name,
            mc.icon as category_icon
        FROM models m
        JOIN factions f ON m.faction_id = f.id
        JOIN alignments a ON f.alignment_id = a.id
        JOIN game_systems gs ON a.game_system_id = gs.id
        LEFT JOIN model_categories mc ON m.category_id = mc.id
        WHERE m.id = ?
    ''', (model_id,))
    
    model = cursor.fetchone()
    
    if not model:
        flash('Modell nicht gefunden', 'error')
        return redirect(url_for('home'))
    
    # Alle Fotos für dieses Modell
    cursor.execute('''
        SELECT id, photo_path, description, is_primary
        FROM model_photos
        WHERE model_id = ?
        ORDER BY is_primary DESC, uploaded_at DESC
    ''', (model_id,))
    
    photos = cursor.fetchall()
    conn.close()
    
    breadcrumb = [
        {'name': 'Home', 'url': url_for('home')},
        {'name': model['system_name'], 'url': url_for('show_alignments', system_id=model['system_id'])},
        {'name': model['alignment_name'], 'url': url_for('show_factions', alignment_id=model['alignment_id'])},
        {'name': model['faction_name'], 'url': url_for('show_models', faction_id=model['faction_id'])},
        {'name': model['name'], 'url': None}
    ]
    
    return render_template('model_detail.html',
                         model=model,
                         photos=photos,
                         breadcrumb=breadcrumb)

@app.route('/model/<int:model_id>/edit', methods=['POST'])
def edit_model(model_id):
    """Modell-Daten bearbeiten (Paint Recipe, Quantities)"""
    conn = get_db()
    cursor = conn.cursor()
    
    paint_recipe = request.form.get('paint_recipe', '').strip()
    try:
        quantity_owned, quantity_built, quantity_painted = quantities_from_form()
    except ValueError as exc:
        flash(str(exc), 'error')
        conn.close()
        return redirect(url_for('show_model_detail', model_id=model_id))
    notes = request.form.get('notes', '').strip()
    
    try:
        cursor.execute('''
            UPDATE models 
            SET paint_recipe = ?, 
                quantity_owned = ?, 
                quantity_built = ?, 
                quantity_painted = ?,
                notes = ?
            WHERE id = ?
        ''', (paint_recipe if paint_recipe else None, 
              quantity_owned, quantity_built, quantity_painted, 
              notes if notes else None, 
              model_id))
        conn.commit()
        flash('Änderungen gespeichert!', 'success')
    except Exception as e:
        flash(f'Fehler beim Speichern: {str(e)}', 'error')
    
    conn.close()
    return redirect(url_for('show_model_detail', model_id=model_id))

@app.route('/model/<int:model_id>/add_photo', methods=['POST'])
def add_model_photo(model_id):
    """Neues Foto zu Modell hinzufügen"""
    conn = get_db()
    cursor = conn.cursor()
    
    if not cursor.execute('SELECT 1 FROM models WHERE id = ?', (model_id,)).fetchone():
        conn.close()
        abort(404)
    if 'photo' not in request.files:
        conn.close()
        flash('Kein Foto ausgewählt', 'error')
        return redirect(url_for('show_model_detail', model_id=model_id))
    
    file = request.files['photo']
    description = request.form.get('description', '').strip()
    
    if file.filename:
        filename = save_uploaded_file(file, config.UPLOAD_MODELS)
        if filename:
            photo_path = f"models/{filename}"
            cursor.execute('''
                INSERT INTO model_photos (model_id, photo_path, description, is_primary)
                VALUES (?, ?, ?, 0)
            ''', (model_id, photo_path, description if description else None))
            conn.commit()
            flash('Foto erfolgreich hochgeladen!', 'success')
        else:
            flash('Foto-Format nicht unterstützt', 'error')
    
    conn.close()
    return redirect(url_for('show_model_detail', model_id=model_id))

@app.route('/model/<int:model_id>/set_primary_photo/<int:photo_id>', methods=['POST'])
def set_primary_photo(model_id, photo_id):
    """Setzt ein Foto als Hauptfoto"""
    conn = get_db()
    cursor = conn.cursor()
    
    if not cursor.execute('SELECT 1 FROM model_photos WHERE id = ? AND model_id = ?',
                          (photo_id, model_id)).fetchone():
        conn.close()
        abort(404)

    # Alle Photos dieses Modells auf nicht-primary setzen
    cursor.execute('UPDATE model_photos SET is_primary = 0 WHERE model_id = ?', (model_id,))
    
    # Gewähltes Photo als primary setzen
    cursor.execute('UPDATE model_photos SET is_primary = 1 WHERE id = ? AND model_id = ?', (photo_id, model_id))
    
    conn.commit()
    conn.close()
    
    flash('Hauptfoto aktualisiert!', 'success')
    return redirect(url_for('show_model_detail', model_id=model_id))

@app.route('/model/<int:model_id>/delete_photo/<int:photo_id>', methods=['POST'])
def delete_model_photo(model_id, photo_id):
    """Löscht ein Foto"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Hole Photo-Path zum Löschen der Datei
    cursor.execute('SELECT photo_path FROM model_photos WHERE id = ? AND model_id = ?', (photo_id, model_id))
    photo = cursor.fetchone()
    
    if photo:
        # Lösche Datei
        filepath = os.path.join(config.UPLOAD_DIR, photo['photo_path'])
        if os.path.exists(filepath):
            os.remove(filepath)
        
        # Lösche DB-Eintrag
        cursor.execute('DELETE FROM model_photos WHERE id = ?', (photo_id,))
        conn.commit()
        flash('Foto gelöscht!', 'success')
    
    conn.close()
    return redirect(url_for('show_model_detail', model_id=model_id))

@app.route('/model/<int:model_id>/delete', methods=['POST'])
def delete_model(model_id):
    """Löscht ein Modell und alle zugehörigen Fotos"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Hole Faction ID für Redirect
    cursor.execute('SELECT faction_id FROM models WHERE id = ?', (model_id,))
    model = cursor.fetchone()
    
    if not model:
        flash('Modell nicht gefunden', 'error')
        conn.close()
        return redirect(url_for('home'))
    
    faction_id = model['faction_id']
    
    # Hole alle Fotos zum Löschen der Dateien
    cursor.execute('SELECT photo_path FROM model_photos WHERE model_id = ?', (model_id,))
    photos = cursor.fetchall()
    
    # Lösche Foto-Dateien
    for photo in photos:
        filepath = os.path.join(config.UPLOAD_DIR, photo['photo_path'])
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except Exception as e:
                print(f"Fehler beim Löschen von {filepath}: {e}")
    
    # Lösche Modell (Photos werden automatisch gelöscht durch CASCADE)
    cursor.execute('DELETE FROM models WHERE id = ?', (model_id,))
    conn.commit()
    conn.close()
    
    flash('Modell erfolgreich gelöscht!', 'success')
    return redirect(url_for('show_models', faction_id=faction_id))

# ============================================================
# ADMIN ROUTES - Catalog Import
# ============================================================

@app.route('/admin/catalog')
def admin_catalog():
    """Admin-Seite für Katalog-Import"""
    try:
        from catalog_scanner import CatalogScanner
        
        scanner = CatalogScanner()
        catalogs = scanner.scan()
        
        # Gruppiere nach Game System → Alignment
        systems = {}
        for catalog in catalogs:
            system = catalog['metadata']['game_system']
            alignment = catalog['metadata']['alignment']
            
            if system not in systems:
                systems[system] = {}
            
            if alignment not in systems[system]:
                systems[system][alignment] = {
                    'catalogs': [],
                    'total_factions': 0,
                    'total_models': 0
                }
            
            # Füge Katalog zum Alignment hinzu
            systems[system][alignment]['catalogs'].append(catalog)
            systems[system][alignment]['total_factions'] += catalog['faction_count']
            systems[system][alignment]['total_models'] += catalog['model_count']
        
        return render_template('admin/catalog_import.html', systems=systems)
    
    except ImportError as e:
        flash(f'❌ catalog_scanner.py not found! Place it in the project root.', 'error')
        return redirect(url_for('home'))
    except Exception as e:
        flash(f'❌ Error: {e}', 'error')
        return redirect(url_for('home'))


@app.route('/admin/catalog/import', methods=['POST'])
def admin_catalog_import():
    """Führt Katalog-Import aus"""
    try:
        from catalog_importer import CatalogImporter
        
        selections = request.form.getlist('faction_select')
        overwrite = request.form.get('overwrite') == 'on'
        
        if not selections:
            flash('⚠️ No factions selected!', 'warning')
            return redirect(url_for('admin_catalog'))
        
        # Gruppiere nach Datei
        by_file = {}
        for selection in selections:
            file, faction = selection.split(':', 1)
            if file not in by_file:
                by_file[file] = []
            by_file[file].append(faction)
        
        # Import
        importer = CatalogImporter()
        total_stats = {'factions': 0, 'models': 0, 'skipped': 0}
        
        try:
            for file, factions in by_file.items():
                stats = importer.import_catalog(file, factions, overwrite)
                total_stats['factions'] += stats['factions']
                total_stats['models'] += stats['models']
                total_stats['skipped'] += stats['skipped']
        finally:
            importer.close()

        flash(f'✅ Imported {total_stats["factions"]} factions with {total_stats["models"]} models!', 'success')
        if total_stats['skipped'] > 0:
            flash(f'⏭️ Skipped {total_stats["skipped"]} existing factions', 'info')
        
        return redirect(url_for('home'))
    
    except ImportError as e:
        flash(f'❌ catalog_importer.py not found!', 'error')
        return redirect(url_for('admin_catalog'))
    except Exception as e:
        flash(f'❌ Import error: {e}', 'error')
        return redirect(url_for('admin_catalog'))



if __name__ == '__main__':
    print("\n" + "="*60)
    print("🎨 Miniature Paint Database")
    print("="*60)
    print(f"🌐 URL: http://{config.HOST}:{config.PORT}")
    print(f"📁 Datenbank: {config.DB_PATH}")
    print(f"📸 Uploads: {config.UPLOAD_DIR}")
    print(f"🐛 Debug Mode: {config.DEBUG}")
    print("="*60 + "\n")
    
    app.run(debug=config.DEBUG, host=config.HOST, port=config.PORT)
