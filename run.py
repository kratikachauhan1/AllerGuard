import os
import sys
from pathlib import Path

# Ensure project root is in sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from dotenv import load_dotenv
from app import create_app, db

# Load environment variables
load_dotenv()

env = os.environ.get('FLASK_ENV', 'production' if os.environ.get('VERCEL') else 'development')
app = create_app(env)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    host = os.environ.get('HOST', '127.0.0.1')
    app.run(host=host, port=port, debug=(env == 'development'))
