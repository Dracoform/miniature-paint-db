import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sqlite3
from contextlib import closing

import config
import catalog_importer
from catalog_scanner import CatalogScanner
from init_db import init_database


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        values = dict(DB_DIR=str(root), DB_PATH=str(root / 'test.db'),
                      UPLOAD_MODELS=str(root / 'models'), UPLOAD_FACTIONS=str(root / 'factions'))
        self.config_patch = patch.multiple(config, **values)
        self.config_patch.start()
        self.addCleanup(self.config_patch.stop)
        self.import_patch = patch.object(catalog_importer, 'DB_PATH', values['DB_PATH'])
        self.import_patch.start()
        self.addCleanup(self.import_patch.stop)
        init_database()

    def test_scanner_and_safe_refresh(self):
        catalogs = CatalogScanner().scan()
        self.assertEqual({c['file'] for c in catalogs}, {p.name for p in (Path(config.BASE_DIR) / 'datenquelle').glob('*.json')})
        self.assertGreaterEqual(sum(c['model_count'] for c in catalogs), 1521)
        # Explicitly cover a catalog containing duplicate model names.
        catalog = next(c for c in catalogs if c['file'] ==
                       'GW_wh40k_astra_militarum_10th_edition.json')
        faction = catalog['factions'][0]['name']
        importer = catalog_importer.CatalogImporter()
        self.addCleanup(importer.close)
        first = importer.import_catalog(catalog['file'], [faction])
        self.assertGreater(first['models'], 0)
        self.assertLess(first['models'], catalog['factions'][0]['model_count'])
        self.assertEqual(importer.import_catalog(catalog['file'], [faction])['skipped'], 1)
        with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
            model_id = conn.execute('SELECT id FROM models LIMIT 1').fetchone()[0]
            conn.execute("UPDATE models SET quantity_owned=3, quantity_built=2, quantity_painted=1, paint_recipe='recipe', notes='notes' WHERE id=?", (model_id,))
            conn.execute("INSERT INTO model_photos (model_id, photo_path) VALUES (?, 'models/photo.png')", (model_id,))
            conn.execute("INSERT INTO paint_recipes (model_id, part_name, step_order) VALUES (?, 'armor', 1)", (model_id,))
        importer.import_catalog(catalog['file'], [faction], overwrite=True)
        with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM models').fetchone()[0], first['models'])
            self.assertEqual(conn.execute('SELECT quantity_owned, quantity_built, quantity_painted, paint_recipe, notes FROM models WHERE id=?', (model_id,)).fetchone(), (3, 2, 1, 'recipe', 'notes'))
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM model_photos WHERE model_id=?', (model_id,)).fetchone()[0], 1)
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM paint_recipes WHERE model_id=?', (model_id,)).fetchone()[0], 1)
            self.assertEqual(conn.execute('PRAGMA foreign_key_check').fetchall(), [])

    def test_december_catalogs_import(self):
        catalogs = {c['file']: c for c in CatalogScanner().scan()}
        cases = [
            ('Archon_StarCraft_TMG_2026.json', 'StarCraft: TMG',
             {'Terran', 'Protoss', 'Zerg'}, 36),
            ('Warlord_Konflikt_47_2026.json', "Konflikt '47",
             {'Axis', 'British Commonwealth', 'Empire of Japan', 'Soviet Bloc', 'United States'}, 95),
            ('GW_wh40k_adeptus_titanicus_2026.json', 'Warhammer 40,000',
             {'Adeptus Titanicus'}, 4),
        ]
        importer = catalog_importer.CatalogImporter()
        self.addCleanup(importer.close)
        for file, system, factions, count in cases:
            with self.subTest(system=system):
                catalog = catalogs[file]
                self.assertEqual(catalog['metadata']['game_system'], system)
                self.assertEqual({f['name'] for f in catalog['factions']}, factions)
                self.assertEqual(catalog['model_count'], count)
                self.assertEqual(importer.import_catalog(file, list(factions)),
                                 {'factions': len(factions), 'models': count, 'skipped': 0})
                self.assertEqual(importer.import_catalog(file, list(factions))['skipped'], len(factions))
                self.assertEqual(importer.import_catalog(file, list(factions), overwrite=True)['models'], count)
        with closing(sqlite3.connect(config.DB_PATH)) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM game_systems').fetchone()[0], 7)
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM models').fetchone()[0], 135)
            self.assertEqual(conn.execute('PRAGMA foreign_key_check').fetchall(), [])
            rows = set(conn.execute('''
                SELECT g.name, f.name, m.name FROM models m
                JOIN factions f ON f.id=m.faction_id
                JOIN alignments a ON a.id=f.alignment_id
                JOIN game_systems g ON g.id=a.game_system_id
            '''))
            self.assertIn(('StarCraft: TMG', 'Terran', 'Goliath'), rows)
            self.assertIn(('StarCraft: TMG', 'Protoss', 'Reaver'), rows)
            self.assertIn(('StarCraft: TMG', 'Zerg', 'Infested Marine'), rows)
            self.assertIn(("Konflikt '47", 'Axis', 'Schreckwulfen'), rows)
            self.assertIn(("Konflikt '47", 'Soviet Bloc', 'Moroz Gul'), rows)
            self.assertIn(('Warhammer 40,000', 'Adeptus Titanicus', 'Warhound Titan'), rows)

    def test_repeated_initialization_and_migration(self):
        with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
            conn.execute('ALTER TABLE models DROP COLUMN paint_recipe')
        init_database()
        init_database()
        with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
            self.assertIn('paint_recipe', [row[1] for row in conn.execute('PRAGMA table_info(models)')])
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM game_systems').fetchone()[0], 5)

    def test_catalog_path_rejected(self):
        importer = catalog_importer.CatalogImporter()
        self.addCleanup(importer.close)
        with self.assertRaises(ValueError):
            importer.import_catalog('../README.md', [])
