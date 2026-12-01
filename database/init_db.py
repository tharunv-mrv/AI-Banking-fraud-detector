#!/usr/bin/env python
"""
Database Schema Initializer for MySQL 8 / SQLite
Usage:
    py database/init_db.py [--mysql]
"""
import sys
import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from config import Config
from app import create_app
from models import db

def init_database():
    print("==========================================================")
    print(" AI-Based Banking Fraud Detection - Database Initializer  ")
    print("==========================================================")
    
    app = create_app()
    with app.app_context():
        print(f"Target Database URI: {app.config['SQLALCHEMY_DATABASE_URI']}")
        print("Creating normalized tables and indexes...")
        db.create_all()
        print("Schema initialized successfully!")
        print("Tables verified:")
        for table in db.metadata.tables.keys():
            print(f"  - {table}")
        print("==========================================================")

if __name__ == '__main__':
    init_database()
