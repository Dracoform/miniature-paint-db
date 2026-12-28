# Miniature Paint Database (PaintDB)

A self-hosted Flask/SQLite application for tracking tabletop miniature collections, painting progress, photos and paint recipes across game systems.

## Source version 1.0.0

- Organize game systems, alignments, factions, categories and miniature models.
- Track owned, built and painted quantities.
- Document faction color schemes and model-level paint recipes.
- Upload photos and select a primary image.
- Import 48 bundled JSON catalogs (1,656 model entries), including StarCraft: TMG and Konflikt '47.
- Back up your local database and uploads.

## Quick start (build this source)

```sh
git clone https://github.com/Dracoform/miniature-paint-db.git
cd miniature-paint-db
docker compose up -d --build
```

Open http://localhost:5000. Compose binds to loopback by default. To enable LAN access, set `PAINTDB_BIND=0.0.0.0` and configure a password. Do not expose this single-user Flask application directly to the internet; use a trusted network or authenticated HTTPS reverse proxy. Basic authentication requires HTTPS on untrusted networks.

The previously published image remains at [Docker Hub](https://hub.docker.com/r/dracoform/miniature-paint-db); it may not yet contain this source version. Build locally for v1.0.0.

### Configuration

| Variable | Default |
| --- | --- |
| FLASK_HOST | 127.0.0.1 (0.0.0.0 in Docker) |
| FLASK_PORT | 5000 |
| FLASK_DEBUG | False |
| SECRET_KEY | Random at process startup; set a persistent random secret to retain sessions |
| PAINTDB_USERNAME | admin |
| PAINTDB_PASSWORD | Empty (authentication disabled; local/trusted access only) |

Runtime data lives in `/app/data` (database and uploads) and `/app/backups`. Never commit these directories or local secrets.

### Manual local development

```sh
python -m venv .venv
# Activate the virtual environment for your platform.
python -m pip install -r requirements.txt
python init_db.py
python app.py
```

Run tests with `python -m unittest discover -s tests -v`.

### Catalog refresh

The refresh option updates categories of existing matching model names and adds missing models; it preserves existing IDs, counts, notes, recipes, photos and faction paint schemes. Models no longer listed in the catalog are retained. Duplicate model names within a faction catalog are processed once, using their first listed category. Catalogs are dated painting and collection snapshots, not a guarantee of current rules or model availability. The December 2026 additions cover StarCraft: TMG, Konflikt '47 and full-size Imperial Titans; the new game systems are created automatically when their factions are imported. Source links are included in the new catalogs. Older catalogs have not been comprehensively re-audited.

### Backup and migration

Stop the service before copying `data/` or running `python backup.py` for a consistent archive. Restore into an empty data directory while stopped. Back up before upgrading. Container startup runs idempotent schema initialization and migrations. Older databases with orphaned rows should be backed up and reviewed; v1 does not silently delete them.

## License and support

GPL-3.0-or-later; see LICENSE.txt. Game and miniature names belong to their respective owners; this independent project is not affiliated with any manufacturer. Catalog data is descriptive, not official game rules.

[Issues](https://github.com/Dracoform/miniature-paint-db/issues) | [Docker Hub](https://hub.docker.com/r/dracoform/miniature-paint-db)
