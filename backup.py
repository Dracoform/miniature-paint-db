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



#!/usr/bin/env python3
import shutil
import os
from datetime import datetime
import config

def create_backup():
    """Erstellt ein komplettes Backup (DB + Fotos) als ZIP"""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_name = f"warhammer_backup_{timestamp}"
    
    # Backup-Ordner AUSSERHALB von data/ erstellen
    backup_dir = os.path.join(config.BASE_DIR, 'backups')
    os.makedirs(backup_dir, exist_ok=True)
    
    backup_path = os.path.join(backup_dir, backup_name)
    
    print(f"🔄 Erstelle Backup...")
    print(f"   Quelle: {config.DATA_DIR}")
    
    # Erstelle ZIP mit kompletten data/ Ordner
    shutil.make_archive(
        backup_path,
        'zip',
        config.DATA_DIR
    )
    
    backup_size = os.path.getsize(f"{backup_path}.zip") / 1024 / 1024
    
    print(f"✅ Backup erstellt!")
    print(f"   Datei: {backup_name}.zip")
    print(f"   Größe: {backup_size:.2f} MB")
    print(f"   Pfad: {backup_dir}")
    
    return f"{backup_path}.zip"

def list_backups():
    """Zeigt alle vorhandenen Backups"""
    backup_dir = os.path.join(config.BASE_DIR, 'backups')
    
    if not os.path.exists(backup_dir):
        print("Keine Backups vorhanden.")
        return
    
    backups = sorted([f for f in os.listdir(backup_dir) if f.endswith('.zip')], reverse=True)
    
    if not backups:
        print("Keine Backups vorhanden.")
        return
    
    print("\n📦 Vorhandene Backups:")
    print("-" * 60)
    
    for backup in backups:
        filepath = os.path.join(backup_dir, backup)
        size = os.path.getsize(filepath) / 1024 / 1024
        mtime = datetime.fromtimestamp(os.path.getmtime(filepath))
        print(f"   {backup}")
        print(f"      Größe: {size:.2f} MB | Datum: {mtime.strftime('%Y-%m-%d %H:%M:%S')}")
    
    print("-" * 60)

if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == 'list':
        list_backups()
    else:
        create_backup()
        print("\n💡 Tipp: Mit 'python backup.py list' alle Backups anzeigen")
