"""
Database initialization and seeding script for AllerGuard.
Run this script to initialize all tables and populate standard allergen taxonomies.
"""

import sys
import os
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app, db
from app.services.knowledge_base import seed_default_knowledge_base

def init_database(env='development'):
    print(f"Initializing AllerGuard database for environment: {env}...")
    app = create_app(env)

    with app.app_context():
        # Create all tables
        db.create_all()
        print("✓ Database tables created successfully.")

        # Seed knowledge base
        seed_default_knowledge_base(db.session)
        print("✓ Allergen taxonomy and category knowledge base seeded successfully.")

if __name__ == '__main__':
    env_target = os.environ.get('FLASK_ENV', 'development')
    init_database(env_target)
    print("Database setup complete.")
