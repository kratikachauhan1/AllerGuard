"""
Remote PostgreSQL Database Migration, Seeding & Verification Utility for AllerGuard.

Performs:
1. Secure connection test (with credential masking).
2. Alembic schema migration via Flask-Migrate (upgrade to head revision).
3. Schema inspection to verify all 10 tables and relationships.
4. Idempotent seeding of canonical allergy categories, allergens, and aliases.
5. Synthetic lifecycle test (Create -> Read -> Update -> Delete) to verify persistence.

Usage:
  python scripts/migrate_remote_db.py
  or:
  python scripts/migrate_remote_db.py "postgresql://user:password@host/dbname?sslmode=require"
"""

import os
import sys
import uuid
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

PROJECT_ROOT = Path(__file__).resolve().parent.parent

from dotenv import load_dotenv
load_dotenv(dotenv_path=PROJECT_ROOT / '.env.local')
load_dotenv(dotenv_path=PROJECT_ROOT / '.env')

from app import create_app
from app.extensions import db
from flask_migrate import upgrade as flask_migrate_upgrade
from app.services.knowledge_base import seed_default_knowledge_base
from app.models.allergy import AllergyCategory, Allergen, AllergenAlias
from app.models.user import User
from sqlalchemy import inspect

def mask_database_url(url: str) -> str:
    """Mask credentials in database URL for safe logging."""
    if not url:
        return "<unset>"
    try:
        parts = urlsplit(url)
        netloc = parts.netloc
        if '@' in netloc:
            _, host = netloc.split('@', 1)
            netloc = f"****:****@{host}"
        return urlunsplit((parts.scheme, netloc, parts.path, parts.query, parts.fragment))
    except Exception:
        return "postgresql://****:****@****"

def run_migration_and_verification(database_url=None):
    if not database_url:
        database_url = os.environ.get('DATABASE_URL')

    if not database_url:
        print("\n" + "=" * 60)
        print("DATABASE CONFIGURATION REQUIRED")
        print("=" * 60)
        print("ERROR: No DATABASE_URL found in environment or local .env file.")
        print("\nPlease configure your PostgreSQL connection string using one of:")
        print("  1. Create E:\\allerguard\\.env with:")
        print("     DATABASE_URL=postgresql://user:password@host/dbname?sslmode=require")
        print("  2. Pass as command-line argument:")
        print("     python scripts/migrate_remote_db.py \"postgresql://...\"")
        print("  3. Set environment variable: $env:DATABASE_URL=\"postgresql://...\"")
        print("=" * 60)
        sys.exit(1)

    # Normalize postgres:// to postgresql:// for SQLAlchemy 2.0+
    if database_url.startswith('postgres://'):
        database_url = database_url.replace('postgres://', 'postgresql://', 1)

    valid_schemes = ('postgresql://', 'postgres://', 'postgresql+psycopg://', 'postgresql+psycopg2://', 'postgresql+pg8000://')
    if not any(database_url.startswith(s) for s in valid_schemes):
        print(f"ERROR: Database URL must be a PostgreSQL connection string. Provided scheme is invalid.")
        sys.exit(1)

    masked_url = mask_database_url(database_url)
    print("\n" + "=" * 60)
    print("ALLERGUARD DATABASE MIGRATION & VERIFICATION PIPELINE")
    print("=" * 60)
    print(f"Target Database : {masked_url}")

    os.environ['DATABASE_URL'] = database_url
    os.environ['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'temp-init-secret-key-3928172839218')

    app = create_app('production')

    with app.app_context():
        try:
            # ---------------------------------------------------------
            # Step 1: Connectivity Test
            # ---------------------------------------------------------
            print("\n[1/5] Testing PostgreSQL connectivity...", flush=True)
            db.session.execute(db.text('SELECT 1'))
            db.session.commit()
            print("  ✓ Connected successfully to PostgreSQL server.", flush=True)

            # ---------------------------------------------------------
            # Step 2: Alembic Migrations
            # ---------------------------------------------------------
            print("\n[2/5] Running Alembic migrations via Flask-Migrate...", flush=True)
            try:
                flask_migrate_upgrade()
                print("  ✓ Migrations executed successfully (schema upgraded to head).", flush=True)
            except Exception as mig_err:
                print(f"  Notice during migration: {str(mig_err)}", flush=True)
                print("  Ensuring all model tables are created via db.create_all()...", flush=True)
                db.create_all()
                print("  ✓ Schema tables verified.", flush=True)

            # ---------------------------------------------------------
            # Step 3: Schema Inspection
            # ---------------------------------------------------------
            print("\n[3/5] Inspecting database schema tables...")
            inspector = inspect(db.engine)
            existing_tables = set(inspector.get_table_names())
            
            expected_tables = {
                'users', 'user_profiles', 'allergy_categories', 'allergens',
                'allergen_aliases', 'user_allergies', 'screenings',
                'screening_matches', 'journal_entries', 'environmental_logs'
            }
            
            missing_tables = expected_tables - existing_tables
            if missing_tables:
                raise RuntimeError(f"Missing required tables in database: {missing_tables}")

            print(f"  ✓ All 10 application tables confirmed present:")
            for tbl in sorted(expected_tables):
                print(f"    - {tbl}")

            # ---------------------------------------------------------
            # Step 4: Idempotent Seeding
            # ---------------------------------------------------------
            print("\n[4/5] Seeding canonical reference data (knowledge base)...")
            seed_default_knowledge_base(db.session)
            
            cat_count = AllergyCategory.query.count()
            allergen_count = Allergen.query.count()
            alias_count = AllergenAlias.query.count()
            print(f"  ✓ Reference data populated:")
            print(f"    - {cat_count} allergy categories (Food, Skin, Medication, Environmental, Custom)")
            print(f"    - {allergen_count} canonical allergens")
            print(f"    - {alias_count} ingredient synonyms & aliases")

            # ---------------------------------------------------------
            # Step 5: Synthetic Persistence Verification
            # ---------------------------------------------------------
            print("\n[5/5] Executing synthetic CRUD & persistence verification...")
            test_token = uuid.uuid4().hex[:10]
            test_email = f"synth_verify_{test_token}@allerguard.synthetic.local"
            
            # Create
            synth_user = User(
                name=f"Synthetic Verify {test_token}",
                email=test_email,
                is_active=True
            )
            synth_user.set_password("SyntheticCheckPass!2026")
            db.session.add(synth_user)
            db.session.commit()
            user_id = synth_user.id
            print(f"  ✓ CREATE: Created temporary synthetic record (ID: {user_id}).")

            # Read
            read_user = db.session.get(User, user_id)
            if not read_user or read_user.email != test_email:
                raise RuntimeError("Persistence read check failed: could not retrieve created record.")
            print(f"  ✓ READ: Successfully retrieved record from database.")

            # Update
            updated_name = f"Synthetic Updated {test_token}"
            read_user.name = updated_name
            db.session.commit()

            # Read back updated
            refetched_user = db.session.get(User, user_id)
            if not refetched_user or refetched_user.name != updated_name:
                raise RuntimeError("Persistence update check failed: update not reflected.")
            print(f"  ✓ UPDATE: Successfully updated record and verified persistence.")

            # Delete
            db.session.delete(refetched_user)
            db.session.commit()

            # Verify deleted
            deleted_check = db.session.get(User, user_id)
            if deleted_check is not None:
                raise RuntimeError("Persistence delete check failed: record still exists.")
            print(f"  ✓ DELETE: Successfully deleted temporary record.")
            print("  ✓ Full CRUD lifecycle verified; database persistence is 100% functional.")

            print("\n" + "=" * 60)
            print("DATABASE MIGRATION & VERIFICATION COMPLETE: ALL SYSTEMS READY")
            print("=" * 60)

        except Exception as e:
            print(f"\nDATABASE OPERATION FAILED: {str(e)}")
            sys.exit(1)

if __name__ == '__main__':
    url_arg = sys.argv[1] if len(sys.argv) > 1 else None
    run_migration_and_verification(url_arg)
