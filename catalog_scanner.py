import os
import json
from typing import List, Dict
from pathlib import Path
from config import BASE_DIR

class CatalogScanner:
    """Scannt datenquelle/ Verzeichnis und extrahiert Metadata"""
    
    def __init__(self, catalog_dir=None):
        self.catalog_dir = Path(catalog_dir) if catalog_dir else Path(BASE_DIR) / "datenquelle"
        self.catalogs = []
    
    def scan(self) -> List[Dict]:
        """Scannt alle JSON-Dateien und extrahiert Metadata"""
        if not self.catalog_dir.exists():
            print(f"⚠️  Catalog directory not found: {self.catalog_dir}")
            return []
        
        self.catalogs = []
        
        for json_file in sorted(self.catalog_dir.glob('*.json')):
            try:
                catalog = self.load_catalog(json_file)
                if self.validate_catalog(catalog):
                    self.catalogs.append({
                        'file': json_file.name,
                        'metadata': catalog['metadata'],
                        'faction_count': len(catalog['factions']),
                        'model_count': sum(len(f['models']) for f in catalog['factions']),
                        'factions': [
                            {
                                'name': f['faction_name'],
                                'display_name': f['faction_display_name'],
                                'model_count': len(f['models'])
                            }
                            for f in catalog['factions']
                        ]
                    })
                    print(f"✅ Loaded: {json_file.name} - {catalog['metadata']['game_system']}")
                else:
                    print(f"⚠️  Invalid schema: {json_file.name}")
            except Exception as e:
                print(f"❌ Error loading {json_file.name}: {e}")
        
        return self.catalogs
    
    def load_catalog(self, file_path: Path) -> Dict:
        """Lädt eine Katalog-Datei"""
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def validate_catalog(self, catalog: Dict) -> bool:
        """Validiert Katalog-Struktur"""
        required_fields = ['schema_version', 'metadata', 'factions']
        
        if not all(field in catalog for field in required_fields):
            return False
        
        metadata_fields = ['game_system', 'alignment', 'edition']
        if not all(field in catalog['metadata'] for field in metadata_fields):
            return False
        
        # Validiere Fraktionen
        for faction in catalog['factions']:
            if not all(field in faction for field in ['faction_name', 'models']):
                return False
            
            # Validiere Modelle
            for model in faction['models']:
                if not all(field in model for field in ['name', 'category']):
                    return False
        
        return True
    
    def get_by_system(self, game_system: str) -> List[Dict]:
        """Gibt alle Kataloge für ein bestimmtes Game System zurück"""
        return [c for c in self.catalogs if c['metadata']['game_system'] == game_system]
    
    def get_all_systems(self) -> List[str]:
        """Gibt Liste aller verfügbaren Game Systems zurück"""
        return list(set(c['metadata']['game_system'] for c in self.catalogs))


# Test
if __name__ == '__main__':
    scanner = CatalogScanner()
    catalogs = scanner.scan()
    
    print(f"\n📦 Found {len(catalogs)} catalogs")
    print(f"🎮 Game Systems: {scanner.get_all_systems()}")
    
    for catalog in catalogs:
        print(f"\n{catalog['metadata']['game_system']} - {catalog['metadata']['alignment']}")
        print(f"  📁 File: {catalog['file']}")
        print(f"  🏴 Factions: {catalog['faction_count']}")
        print(f"  🎨 Models: {catalog['model_count']}")
