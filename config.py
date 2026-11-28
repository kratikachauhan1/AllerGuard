import os
from pathlib import Path
from datetime import timedelta

BASE_DIR = Path(__file__).resolve().parent

class Config:
    """Base configuration with secure defaults."""
    SECRET_KEY = os.environ.get('SECRET_KEY', 'allerguard-dev-default-key-change-in-prod-7d9f1a8c')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Upload settings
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
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        f"sqlite:///{BASE_DIR / 'instance' / 'allerguard_dev.db'}"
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
        if not (database_url.startswith('postgresql://') or database_url.startswith('postgres://')):
            raise ValueError(
                f"CRITICAL ERROR: Production database must be PostgreSQL. Provided URI is invalid."
            )
        
        secret_key = os.environ.get('SECRET_KEY')
        if not secret_key or secret_key.startswith('allerguard-dev'):
            raise ValueError(
                "CRITICAL SECURITY ERROR: A unique, cryptographically strong SECRET_KEY must be "
                "provided via environment variable in production."
            )
        cls.SQLALCHEMY_DATABASE_URI = database_url


config_by_name = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
