import sqlite3
from typing import List, Dict
from pathlib import Path
import json
from config import DB_PATH, BASE_DIR

class CatalogImporter:
    """Generischer Importer für Katalog-Dateien"""
    
    def __init__(self):
        self.conn = sqlite3.connect(DB_PATH)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.cursor = self.conn.cursor()
    
    def import_catalog(self, catalog_file: str, selected_factions: List[str], overwrite: bool = False):
        """
        Importiert ausgewählte Fraktionen aus Katalog
        
        Args:
            catalog_file: Pfad zur JSON-Datei
            selected_factions: Liste der zu importierenden Fraktionsnamen
            overwrite: Überschreibt existierende Fraktionen
        """
        # Lade Katalog
        catalog_dir = (Path(BASE_DIR) / 'datenquelle').resolve()
        path = (catalog_dir / catalog_file).resolve()
        if path.parent != catalog_dir or path.suffix.lower() != '.json':
            raise ValueError('Invalid catalog filename')
        with path.open('r', encoding='utf-8') as f:
            catalog = json.load(f)
        
        metadata = catalog['metadata']
        game_system = metadata['game_system']
        alignment_name = metadata['alignment']
        
        # Finde/Erstelle Game System
        system_id = self._get_or_create_system(game_system)
        
        # Finde/Erstelle Alignment
        alignment_id = self._get_or_create_alignment(alignment_name, system_id)
        
        stats = {'factions': 0, 'models': 0, 'skipped': 0}
        
        # Importiere ausgewählte Fraktionen
        for faction_data in catalog['factions']:
            if faction_data['faction_name'] not in selected_factions:
                continue
            
            result = self._import_faction(
                faction_data, 
                alignment_id, 
                system_id, 
                overwrite
            )
            
            if result:
                stats['factions'] += 1
                stats['models'] += result
            else:
                stats['skipped'] += 1
        
        self.conn.commit()
        return stats
    
    def _get_or_create_system(self, name: str) -> int:
        """Findet oder erstellt Game System"""
        self.cursor.execute('SELECT id FROM game_systems WHERE name = ?', (name,))
        row = self.cursor.fetchone()
        
        if row:
            return row['id']
        
        # Erstelle neues System
        self.cursor.execute('''
            INSERT INTO game_systems (name, icon)
            VALUES (?, ?)
        ''', (name, '🎮'))
        
        return self.cursor.lastrowid
    
    def _get_or_create_alignment(self, name: str, system_id: int) -> int:
        """Findet oder erstellt Alignment"""
        self.cursor.execute('''
            SELECT id FROM alignments 
            WHERE name = ? AND game_system_id = ?
        ''', (name, system_id))
        row = self.cursor.fetchone()
        
        if row:
            return row['id']
        
        # Erstelle neues Alignment
        self.cursor.execute('''
            INSERT INTO alignments (name, game_system_id, icon)
            VALUES (?, ?, ?)
        ''', (name, system_id, '⚔️'))
        
        return self.cursor.lastrowid
    
    def _import_faction(self, faction_data: Dict, alignment_id: int, system_id: int, overwrite: bool) -> int:
        """Importiert eine Fraktion mit allen Modellen"""
        faction_name = faction_data.get('faction_display_name') or faction_data['faction_name']
        
        # Prüfe ob existiert
        self.cursor.execute('''
            SELECT id FROM factions 
            WHERE name = ? AND alignment_id = ?
        ''', (faction_name, alignment_id))
        
        existing = self.cursor.fetchone()
        
        if existing and not overwrite:
            print(f"⏭️  Skipped: {faction_name} (already exists)")
            return 0
        
        if existing:
            # Refresh only catalog fields; never delete collection records.
            faction_id = existing['id']
        else:
            self.cursor.execute(
                'INSERT INTO factions (name, alignment_id, general_paint_scheme) VALUES (?, ?, ?)',
                (faction_name, alignment_id, faction_data.get('general_paint_scheme', ''))
            )
            faction_id = self.cursor.lastrowid

        model_count = 0
        seen_names = set()

        # Catalogs may contain the same model under multiple categories.
        # Keep the first category deterministically and count each model once.
        # Existing duplicate collection records are never deleted.
        for model_data in faction_data['models']:
            name = model_data['name']
            if name in seen_names:
                continue
            seen_names.add(name)
            # Finde/Erstelle Kategorie
            category_id = self._get_or_create_category(
                model_data['category'],
                system_id
            )
            
            self.cursor.execute(
                'SELECT id FROM models WHERE faction_id = ? AND name = ?',
                (faction_id, model_data['name'])
            )
            existing_model = self.cursor.fetchone()
            if existing_model:
                self.cursor.execute(
                    'UPDATE models SET category_id = ? WHERE id = ?',
                    (category_id, existing_model['id'])
                )
            else:
                self.cursor.execute(
                    'INSERT INTO models (name, faction_id, category_id) VALUES (?, ?, ?)',
                    (model_data['name'], faction_id, category_id)
                )
            model_count += 1
        
        print(f"✅ Imported: {faction_name} ({model_count} models)")
        return model_count
    
    def _get_or_create_category(self, name: str, system_id: int) -> int:
        """Findet oder erstellt Modell-Kategorie"""
        # Mapping gängiger Kategorie-Namen
        category_mapping = {
            'Character': 'Characters',
            'Characters': 'Characters',
            'Battleline': 'Infantry',
            'Infantry': 'Infantry',
            'Other': 'Infantry',
            'Fahrzeug': 'Vehicles',
            'Vehicle': 'Vehicles',
            'Vehicles': 'Vehicles'
        }
        
        normalized_name = category_mapping.get(name, name)
        
        self.cursor.execute('''
            SELECT id FROM model_categories 
            WHERE name = ? AND game_system_id = ?
        ''', (normalized_name, system_id))
        
        row = self.cursor.fetchone()
        if row:
            return row['id']
        
        # Erstelle neue Kategorie
        self.cursor.execute('''
            INSERT INTO model_categories (name, game_system_id, icon, display_order)
            VALUES (?, ?, ?, ?)
        ''', (normalized_name, system_id, '📦', 99))
        
        return self.cursor.lastrowid
    
    def close(self):
        self.conn.close()
