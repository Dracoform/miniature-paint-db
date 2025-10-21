# 🎨 Miniature Paint Database

A self-hosted web application to manage your miniature painting collection across multiple game systems.

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Docker Pulls](https://img.shields.io/docker/pulls/dracoforme/miniature-paint-db)](https://hub.docker.com/r/dracoform/miniature-paint-db)
[![Python Version](https://img.shields.io/badge/python-3.13-blue)](https://www.python.org/)

## 📖 Overview

Miniature Paint Database is a Flask-based web application designed for tabletop gaming enthusiasts who want to track their miniature collection, document painting techniques, and monitor progress across multiple armies and factions.

Whether you play Warhammer 40K, Age of Sigmar, Infinity, Conquest, or any other miniature wargame - this tool helps you stay organized!

## ✨ Features

- **Hierarchical Organization**: Game Systems → Alignments → Factions → Model Categories → Individual Models
- **Photo Management**: Upload multiple photos per model, set primary photo for thumbnails
- **Paint Recipe Documentation**: Free-text paint recipes per model, general paint schemes per faction
- **Progress Tracking**: Track Owned/Built/Painted quantities with visual progress bars
- **Intelligent Sorting**: Models with data automatically shown first
- **Privacy First**: Self-hosted, your data stays yours, SQLite database (portable)

## 🚀 Quick Start

Docker Run:
docker run -d --name miniature-paint-db -p 5000:5000 -v /path/to/data:/app/data -e SECRET_KEY=change-me --restart unless-stopped deinusername/miniature-paint-db:latest

text

Then open: http://localhost:5000

## 📦 Installation

### Docker Compose (Recommended)

Create docker-compose.yml:
version: '3.8'
services:
miniature-paint-db:
image: deinusername/miniature-paint-db:latest
container_name: miniature-paint-db
ports:
- "5000:5000"
volumes:
- ./data:/app/data
- ./backups:/app/backups
environment:
- SECRET_KEY=your-secret-key-here
- FLASK_DEBUG=False
restart: unless-stopped

text

Start: `docker-compose up -d`

### Unraid

1. Install Docker Compose Manager plugin
2. Copy project to `/mnt/user/appdata/miniature-paint-db/`
3. Use provided docker-compose.yml
4. Start via Compose Manager

Or manually: Add container from Docker Hub with port 5000 and volume mapping

### Manual Python Setup

git clone https://github.com/yourusername/miniature-paint-db.git
cd miniature-paint-db
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python init_db.py
python app.py

text

## ⚙️ Configuration

**Environment Variables:**
- FLASK_HOST (default: 0.0.0.0)
- FLASK_PORT (default: 5000)
- FLASK_DEBUG (default: False)
- SECRET_KEY (CHANGE IN PRODUCTION!)

**Volumes:**
- /app/data - Database and photos (required)
- /app/backups - Backup storage (optional)

## 📚 Usage

1. Add Game System (pre-configured: 40K, AoS, Infinity, Conquest)
2. Create Faction (e.g., "Black Templars" under Imperium)
3. Add Models with categories, photos, quantities
4. Document Paint Recipes in detail view
5. Track progress with visual statistics

## 💾 Backup & Restore

Create backup: `python backup.py`

Manual backup: Stop container, copy data/ folder, restart

Restore: Extract backup ZIP to data/ folder

## 🛠️ Development

Project Structure:
- app.py - Main Flask application
- config.py - Configuration
- init_db.py - Database initialization
- backup.py - Backup utility
- templates/ - HTML templates
- data/ - Runtime data (database + uploads)

Database: SQLite with 5-level hierarchy (game_systems → alignments → factions → models → model_photos)

## 📋 Roadmap

- Structured paint recipes with paint database
- Paint inventory management
- Export/Import (CSV/JSON)
- Multi-user support
- Mobile improvements
- Dark theme toggle

## 📜 License

GNU General Public License v3.0 - see LICENSE file

Any modifications must also be released under GPL-3.0

## ⚠️ Disclaimer

This hobby project is NOT affiliated with Games Workshop, Corvus Belli, Para Bellum, or any game-, paint- or hobbytool manufacturer. All trademarks belong to their respective owners.

## 🙏 Acknowledgments

Built with Flask. Inspired by the miniature painting community.

## 📞 Support

- GitHub Issues: https://github.com/dracoform/miniature-paint-db/issues
- Docker Hub: https://hub.docker.com/r/dracoform/miniature-paint-db

**Happy Painting! 🎨**
