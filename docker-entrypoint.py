#!/usr/bin/env python3
"""Run idempotent migrations before serving every container start."""
import os
import sys
from init_db import init_database

if __name__ == '__main__':
    init_database()
    os.execv(sys.executable, [sys.executable, '/app/app.py'])
