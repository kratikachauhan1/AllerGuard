import os
import sys
from pathlib import Path

# Add project root directory to Python module search path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app

# Vercel's @vercel/python runtime discovers and serves the WSGI 'app' object
env = os.environ.get('FLASK_ENV', 'production')
app = create_app(env)
