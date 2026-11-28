import os
import sys
import traceback
from pathlib import Path

# Add project root directory to Python module search path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Safe fallback WSGI app if serverless environment lacks required config
try:
    from app import create_app
    env = os.environ.get('FLASK_ENV', 'production')
    app = create_app(env)
except Exception as startup_err:
    err_tb = traceback.format_exc()
    print(f"FATAL SERVERLESS STARTUP ERROR: {err_tb}", file=sys.stderr)
    
    # Sanitize traceback to guarantee no secrets are leaked
    safe_tb = err_tb
    for var in ['DATABASE_URL', 'SECRET_KEY', 'NEON_API_KEY']:
        val = os.environ.get(var)
        if val and len(val) > 4:
            safe_tb = safe_tb.replace(val, '******')

    def app(environ, start_response):
        status = '500 Internal Server Error'
        headers = [('Content-Type', 'text/html; charset=utf-8')]
        start_response(status, headers)
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AllerGuard - Configuration Required</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: #f1f5f9;
            color: #1e293b;
            margin: 0;
            padding: 2rem;
            display: flex;
            justify-content: center;
        }}
        .card {{
            background: #ffffff;
            border-radius: 12px;
            box-shadow: 0 10px 25px rgba(0,0,0,0.08);
            max-width: 720px;
            width: 100%;
            padding: 2.5rem;
            border-top: 5px solid #e11d48;
        }}
        h1 {{ color: #0f172a; margin-top: 0; font-size: 1.5rem; }}
        p {{ line-height: 1.6; color: #475569; }}
        .trace {{
            background: #0f172a;
            color: #f8fafc;
            padding: 1.25rem;
            border-radius: 8px;
            overflow-x: auto;
            font-size: 0.82rem;
            line-height: 1.5;
            font-family: monospace;
        }}
        .instructions {{
            background: #f0fdf4;
            border: 1px solid #bbf7d0;
            border-radius: 8px;
            padding: 1.25rem;
            margin-top: 1.5rem;
        }}
        .instructions h3 {{ margin-top: 0; color: #166534; font-size: 1.1rem; }}
        ul {{ margin-bottom: 0; padding-left: 1.25rem; }}
        li {{ margin-bottom: 0.5rem; color: #14532d; }}
        code {{ background: #e2e8f0; padding: 0.2rem 0.4rem; border-radius: 4px; font-size: 0.9em; }}
    </style>
</head>
<body>
    <div class="card">
        <h1>AllerGuard Serverless Startup Notice</h1>
        <p>The application encountered an initialization error during serverless startup on Vercel:</p>
        <pre class="trace">{safe_tb}</pre>
        <div class="instructions">
            <h3>Required Action in Vercel Dashboard:</h3>
            <p>Ensure these environment variables are configured in <strong>Project Settings &gt; Environment Variables</strong>:</p>
            <ul>
                <li><code>FLASK_ENV</code> = <code>production</code></li>
                <li><code>DATABASE_URL</code> = <i>Your Neon PostgreSQL connection string</i></li>
                <li><code>SECRET_KEY</code> = <i>A cryptographically random 32+ character string</i></li>
                <li><code>WTF_CSRF_ENABLED</code> = <code>True</code></li>
            </ul>
            <p>After saving, go to <strong>Deployments</strong> and trigger a <strong>Redeploy</strong>.</p>
        </div>
    </div>
</body>
</html>"""
        return [html.encode('utf-8')]
