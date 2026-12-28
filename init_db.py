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

import sqlite3
import config

def init_database():
    """Erstellt alle Tabellen und befüllt vordefinierte Daten"""
    
    config.ensure_directories()
    
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    cursor = conn.cursor()
    
    print("🔨 Erstelle Tabellen...")
    
    # 1. Game Systems
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS game_systems (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            icon TEXT,
            active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # 2. Alignments
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS alignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            game_system_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            icon TEXT,
            display_order INTEGER,
            FOREIGN KEY (game_system_id) REFERENCES game_systems(id)
        )
    ''')
    
    # 3. Factions
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS factions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            alignment_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            general_paint_scheme TEXT,
            scheme_photo_path TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (alignment_id) REFERENCES alignments(id)
        )
    ''')
    
    # 4. Model Categories
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS model_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            game_system_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            icon TEXT,
            display_order INTEGER,
            FOREIGN KEY (game_system_id) REFERENCES game_systems(id)
        )
    ''')
    
    # 5. Models
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS models (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            faction_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            category_id INTEGER,
            quantity_owned INTEGER DEFAULT 0,
            quantity_built INTEGER DEFAULT 0,
            quantity_painted INTEGER DEFAULT 0,
            notes TEXT,
            paint_recipe TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (faction_id) REFERENCES factions(id),
            FOREIGN KEY (category_id) REFERENCES model_categories(id)
        )
    ''')
    
    # 6. Model Photos
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS model_photos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            model_id INTEGER NOT NULL,
            photo_path TEXT NOT NULL,
            description TEXT,
            is_primary BOOLEAN DEFAULT 0,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (model_id) REFERENCES models(id) ON DELETE CASCADE
        )
    ''')
    
    # 7. Paints
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS paints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            brand TEXT NOT NULL,
            name TEXT NOT NULL,
            paint_type TEXT,
            color_hex TEXT,
            owned BOOLEAN DEFAULT 0,
            UNIQUE(brand, name)
        )
    ''')
    
    # 8. Paint Recipes
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS paint_recipes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            model_id INTEGER NOT NULL,
            part_name TEXT NOT NULL,
            step_order INTEGER NOT NULL,
            paint_id INTEGER,
            technique TEXT,
            mix_ratio TEXT,
            notes TEXT,
            FOREIGN KEY (model_id) REFERENCES models(id) ON DELETE CASCADE,
            FOREIGN KEY (paint_id) REFERENCES paints(id)
        )
    ''')
    
    conn.commit()
    
    # ===================================================================
    # MIGRATIONS: Prüfe und füge fehlende Spalten hinzu
    # ===================================================================
    print("🔄 Prüfe Datenbank-Migrationen...")
    
    # Migration 1: paint_recipe Spalte in models (falls sie fehlt)
    cursor.execute("PRAGMA table_info(models)")
    columns = [column[1] for column in cursor.fetchall()]
    
    if 'paint_recipe' not in columns:
        print("  ➕ Füge Spalte 'paint_recipe' zu models hinzu...")
        cursor.execute('ALTER TABLE models ADD COLUMN paint_recipe TEXT')
        conn.commit()
    else:
        print("  ✓ Spalte 'paint_recipe' existiert bereits")
    
    # Hier können weitere Migrationen hinzugefügt werden:
    # if 'neue_spalte' not in columns:
    #     cursor.execute('ALTER TABLE models ADD COLUMN neue_spalte TEXT')
    
    # ===================================================================
    # Vorbefüllte Daten einfügen
    # ===================================================================
    print("📦 Füge vordefinierte Daten ein...")
    
    cursor.execute('SELECT COUNT(*) FROM game_systems')
    if cursor.fetchone()[0] == 0:
        # Game Systems
        game_systems = [
            ('Warhammer 40,000', '⚔️'),
            ('Age of Sigmar', '🔨'),
            ('Infinity', '🚀'),
            ('Conquest', '🏰'),
            ('Andere', '🎨')
        ]
        cursor.executemany(
            'INSERT INTO game_systems (name, icon) VALUES (?, ?)',
            game_systems
        )
        
        # Alignments für Warhammer 40k
        alignments_40k = [
            (1, 'Imperium', '🦅', 1),
            (1, 'Chaos', '😈', 2),
            (1, 'Xenos', '👽', 3)
        ]
        
        # Alignments für Age of Sigmar
        alignments_aos = [
            (2, 'Order', '⚡', 1),
            (2, 'Chaos', '😈', 2),
            (2, 'Death', '💀', 3),
            (2, 'Destruction', '💥', 4)
        ]
        
        # Alignments für Infinity
        alignments_infinity = [
            (3, 'PanOceania', '🌐', 1),
            (3, 'Yu Jing', '🐉', 2),
            (3, 'Ariadna', '🐺', 3),
            (3, 'Haqqislam', '🌙', 4),
            (3, 'Nomads', '🚀', 5),
            (3, 'Combined Army', '👾', 6)
        ]
        
        # Alignments für Conquest
        alignments_conquest = [
            (4, 'Hundred Kingdoms', '👑', 1),
            (4, 'Spires', '🕷️', 2),
            (4, 'Nords', '⚔️', 3),
            (4, 'Dweghom', '⛏️', 4),
            (4, 'Old Dominion', '💀', 5),
            (4, 'W\'adrhŭn', '🦎', 6)
        ]
        
        # Alignments für "Andere"
        alignments_other = [
            (5, 'Sonstige', '📦', 1)
        ]
        
        all_alignments = (alignments_40k + alignments_aos + 
                         alignments_infinity + alignments_conquest + 
                         alignments_other)
        
        cursor.executemany(
            'INSERT INTO alignments (game_system_id, name, icon, display_order) VALUES (?, ?, ?, ?)',
            all_alignments
        )
        
        # Model Categories
        # Warhammer 40k
        categories_40k = [
            (1, 'Characters', '📌', 1),
            (1, 'Infantry', '👥', 2),
            (1, 'Vehicles', '🚗', 3),
            (1, 'Monsters', '🦖', 4)
        ]
        
        # Age of Sigmar
        categories_aos = [
            (2, 'Heroes', '⭐', 1),
            (2, 'Battleline', '⚔️', 2),
            (2, 'Elites', '💎', 3),
            (2, 'Behemoths', '🐘', 4),
            (2, 'Artillery', '🎯', 5),
            (2, 'Other', '📦', 6)
        ]
        
        # Infinity
        categories_infinity = [
            (3, 'Characters', '📌', 1),
            (3, 'Line Infantry', '👥', 2),
            (3, 'Heavy Infantry', '🛡️', 3),
            (3, 'Remotes', '🤖', 4),
            (3, 'TAGs', '🦾', 5)
        ]
        
        # Conquest
        categories_conquest = [
            (4, 'Character', '📌', 1),
            (4, 'Infantry Regiment', '👥', 2),
            (4, 'Cavalry Regiment', '🐴', 3),
            (4, 'Monster', '🦖', 4),
            (4, 'War Machine', '⚙️', 5)
        ]
        
        # Andere
        categories_other = [
            (5, 'Modelle', '🎭', 1)
        ]
        
        all_categories = (categories_40k + categories_aos + categories_infinity + 
                         categories_conquest + categories_other)
        
        cursor.executemany(
            'INSERT INTO model_categories (game_system_id, name, icon, display_order) VALUES (?, ?, ?, ?)',
            all_categories
        )
        
        print(f"  ✓ {len(game_systems)} Game Systems eingefügt")
        print(f"  ✓ {len(all_alignments)} Alignments eingefügt")
        print(f"  ✓ {len(all_categories)} Model Categories eingefügt")
    else:
        print("  ✓ Vordefinierte Daten bereits vorhanden")
    
    conn.commit()
    conn.close()
    
    print(f"✅ Datenbank initialisiert: {config.DB_PATH}")
    print(f"✅ Upload-Ordner: {config.UPLOAD_DIR}")

if __name__ == '__main__':
    init_database()
