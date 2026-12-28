import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
import config
from init_db import init_database
from app import app

class WebTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        settings = patch.multiple(config, DB_DIR=str(root), DB_PATH=str(root/'test.db'),
                                  UPLOAD_MODELS=str(root/'models'), UPLOAD_FACTIONS=str(root/'factions'),
                                  AUTH_PASSWORD='')
        settings.start()
        self.addCleanup(settings.stop)
        init_database()
        app.testing = True
        self.client = app.test_client()

    def test_pages_and_csrf(self):
        for url in ('/', '/health', '/system/1', '/alignment/1', '/alignment/1/add_faction', '/admin/catalog'):
            self.assertEqual(self.client.get(url).status_code, 200, url)
        self.assertEqual(self.client.post('/alignment/1/add_faction', data={'name':'test'}).status_code, 400)
        with self.client.session_transaction() as session:
            token = session['csrf_token']
        result = self.client.post('/alignment/1/add_faction', data={'name':'test','csrf_token':token})
        self.assertEqual(result.status_code, 302)
        self.assertEqual(self.client.get('/model/1/delete_photo/1').status_code, 405)

    def test_optional_auth(self):
        with patch.object(config, 'AUTH_PASSWORD', 'test-password'):
            self.assertEqual(self.client.get('/').status_code, 401)
            self.assertEqual(self.client.get('/', headers={'Authorization':'Basic YWRtaW46dGVzdC1wYXNzd29yZA=='}).status_code, 200)
            self.assertEqual(self.client.get('/health').status_code, 200)
