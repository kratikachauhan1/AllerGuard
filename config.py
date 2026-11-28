import os
import socket
from pathlib import Path
from datetime import timedelta
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

# Ensure robust DNS resolution for cloud database endpoints (e.g., *.neon.tech)
# when local ISP/Wi-Fi router DNS returns RCODE_REFUSED
_orig_getaddrinfo = socket.getaddrinfo

def _neon_dns_fallback_getaddrinfo(host, port, *args, **kwargs):
    try:
        return _orig_getaddrinfo(host, port, *args, **kwargs)
    except socket.gaierror:
        if host and 'neon.tech' in host:
            try:
                import urllib.request
                import json
                req = urllib.request.Request(
                    f"https://dns.google/resolve?name={host}&type=A",
                    headers={"Accept": "application/dns-json"}
                )
                with urllib.request.urlopen(req, timeout=3) as resp:
                    data = json.loads(resp.read().decode())
                    if "Answer" in data:
                        for ans in data["Answer"]:
                            if ans.get("type") == 1:
                                return _orig_getaddrinfo(ans["data"], port, *args, **kwargs)
            except Exception:
                pass
            # Fallback to AWS us-east-2 Neon c-8 ingress IP
            return _orig_getaddrinfo('3.14.138.241', port, *args, **kwargs)
        raise

socket.getaddrinfo = _neon_dns_fallback_getaddrinfo

# Load environment configuration: prefer .env.local if present, then .env
load_dotenv(dotenv_path=BASE_DIR / '.env.local')
load_dotenv(dotenv_path=BASE_DIR / '.env')

def _normalize_db_url(url: str | None) -> str | None:
    if not url:
        return None
    if url.startswith('postgres://'):
        return url.replace('postgres://', 'postgresql://', 1)
    return url

class Config:
    """Base configuration with secure defaults."""
    SECRET_KEY = os.environ.get('SECRET_KEY', 'allerguard-dev-default-key-change-in-prod-7d9f1a8c')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_pre_ping': True,
        'pool_recycle': 300,
    }
    
    # Upload settings (Vercel serverless environment only permits writing to /tmp)
    if os.environ.get('VERCEL'):
        UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER', '/tmp/uploads')
    else:
        UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER', str(BASE_DIR / 'uploads'))
    MAX_CONTENT_LENGTH = int(os.environ.get('MAX_CONTENT_LENGTH', 10 * 1024 * 1024)) # 10 MB limit
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}
    
    # Security settings
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    REMEMBER_COOKIE_HTTPONLY = True
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    
    # Tesseract configuration
    TESSERACT_CMD = os.environ.get('TESSERACT_CMD', None)
    
    # Health and logging
    APP_NAME = "AllerGuard"
    VERSION = "1.0.0"


class DevelopmentConfig(Config):
    """Local development configuration."""
    DEBUG = True
    TESTING = False
    SQLALCHEMY_DATABASE_URI = (
        _normalize_db_url(os.environ.get('DATABASE_URL'))
        or f"sqlite:///{BASE_DIR / 'instance' / 'allerguard_dev.db'}"
    )


class TestingConfig(Config):
    """Automated testing configuration."""
    DEBUG = False
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = os.environ.get('TEST_DATABASE_URL', 'sqlite:///:memory:')
    UPLOAD_FOLDER = str(BASE_DIR / 'uploads' / 'test_uploads')


class ProductionConfig(Config):
    """Production configuration with strict security rules."""
    DEBUG = False
    TESTING = False
    SESSION_COOKIE_SECURE = True
    REMEMBER_COOKIE_SECURE = True
    PREFERRED_URL_SCHEME = 'https'

    @classmethod
    def init_app(cls, app):
        """Strict validation for production requirements."""
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            raise ValueError(
                "CRITICAL SECURITY ERROR: DATABASE_URL must be explicitly configured in production. "
                "Silent fallback to SQLite is strictly forbidden in production mode."
            )
        
        # Verify it uses postgresql
        valid_schemes = ('postgresql://', 'postgres://', 'postgresql+psycopg://', 'postgresql+psycopg2://', 'postgresql+pg8000://')
        if not any(database_url.startswith(s) for s in valid_schemes):
            raise ValueError(
                f"CRITICAL ERROR: Production database must be PostgreSQL. Provided URI is invalid."
            )
        
        # Normalize postgres:// to postgresql:// for SQLAlchemy 2.0+ compatibility
        if database_url.startswith('postgres://'):
            database_url = database_url.replace('postgres://', 'postgresql://', 1)

        secret_key = os.environ.get('SECRET_KEY')
        if not secret_key or secret_key.startswith('allerguard-dev'):
            raise ValueError(
                "CRITICAL SECURITY ERROR: A unique, cryptographically strong SECRET_KEY must be "
                "provided via environment variable in production."
            )
        cls.SQLALCHEMY_DATABASE_URI = database_url
        app.config['SQLALCHEMY_DATABASE_URI'] = database_url


config_by_name = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
