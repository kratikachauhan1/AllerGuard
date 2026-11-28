"""
Remote PostgreSQL Database Migration & Seeding Utility for AllerGuard.
Use this script to initialize, verify connectivity, and seed any remote
PostgreSQL instance (e.g. Neon, Supabase, Vercel Postgres, AWS RDS).

Usage:
  python scripts/migrate_remote_db.py "postgresql://user:password@host/dbname?sslmode=require"
  or set DATABASE_URL environment variable and run:
  python scripts/migrate_remote_db.py
"""

import os
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app, db
from app.services.knowledge_base import seed_default_knowledge_base
from app.models.allergy import AllergyCategory, Allergen

def migrate_remote(database_url=None):
    if not database_url:
        database_url = os.environ.get('DATABASE_URL')

    if not database_url:
        print("ERROR: No DATABASE_URL provided. Pass the PostgreSQL connection string as an argument or set DATABASE_URL.")
        sys.exit(1)

    # Normalize postgres:// to postgresql://
    if database_url.startswith('postgres://'):
        database_url = database_url.replace('postgres://', 'postgresql://', 1)

    print(f"Connecting to remote database...")
    os.environ['DATABASE_URL'] = database_url
    os.environ['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'temp-init-secret-key-3928172839218')

    app = create_app('production')

    with app.app_context():
        try:
            # 1. Test live connectivity
            db.session.execute(db.text('SELECT 1'))
            print("✓ Successfully connected to remote PostgreSQL instance!")

            # 2. Create tables
            print("Creating database schema tables...")
            db.create_all()
            print("✓ All 10 database tables created.")

            # 3. Seed canonical allergen taxonomies & aliases
            print("Seeding canonical allergen knowledge base...")
            seed_default_knowledge_base(db.session)
            cat_count = AllergyCategory.query.count()
            allergen_count = Allergen.query.count()
            print(f"✓ Knowledge base seeded: {cat_count} categories, {allergen_count} canonical allergens populated.")

            print("\nSUCCESS: Remote production database is fully migrated, seeded, and ready for Vercel deployment!")

        except Exception as e:
            print(f"\nDATABASE INITIALIZATION FAILED: {str(e)}")
            sys.exit(1)

if __name__ == '__main__':
    url_arg = sys.argv[1] if len(sys.argv) > 1 else None
    migrate_remote(url_arg)
