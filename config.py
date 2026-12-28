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

import os
import secrets

# Basis-Verzeichnisse
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')

# Datenbank
DB_DIR = os.path.join(DATA_DIR, 'database')
DB_PATH = os.path.join(DB_DIR, 'miniature.db')

# Uploads
UPLOAD_DIR = os.path.join(DATA_DIR, 'uploads')
UPLOAD_MODELS = os.path.join(UPLOAD_DIR, 'models')
UPLOAD_FACTIONS = os.path.join(UPLOAD_DIR, 'factions')

# Erlaubte Datei-Extensions
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

# Flask Config
SECRET_KEY = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
AUTH_USERNAME = os.environ.get('PAINTDB_USERNAME', 'admin')
AUTH_PASSWORD = os.environ.get('PAINTDB_PASSWORD', '')
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size

# Debug Mode (wird über ENV Variable gesteuert)
DEBUG = os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'

# Host & Port (Docker-ready)
HOST = os.environ.get('FLASK_HOST', '127.0.0.1')
PORT = int(os.environ.get('FLASK_PORT', 5000))

def ensure_directories():
    """Stellt sicher, dass alle nötigen Verzeichnisse existieren"""
    dirs = [DB_DIR, UPLOAD_MODELS, UPLOAD_FACTIONS]
    for directory in dirs:
        os.makedirs(directory, exist_ok=True)
    print(f"✅ Verzeichnisse geprüft/erstellt")
