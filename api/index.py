import os
import sys
from pathlib import Path

# Add project root directory to Python module search path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import run

# Top-level Flask application instance for Vercel WSGI entrypoint
app = run.app
