import os
from datetime import datetime
from flask import Flask, render_template, jsonify, make_response
from config import config_by_name
from app.extensions import db, migrate, login_manager, csrf

def create_app(config_name='development'):
    """Application factory for AllerGuard."""
    app = Flask(__name__)
    
    # Load configuration
    config_class = config_by_name.get(config_name, config_by_name['development'])
    app.config.from_object(config_class)
    
    if hasattr(config_class, 'init_app'):
        config_class.init_app(app)
        
    # Ensure upload directory exists (safely handling read-only filesystems on serverless)
    try:
        os.makedirs(app.config.get('UPLOAD_FOLDER', 'uploads'), exist_ok=True)
        if not os.environ.get('VERCEL'):
            os.makedirs(app.instance_path, exist_ok=True)
    except OSError:
        pass

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    
    # Configure user loader for Flask-Login
    from app.models.user import User
    
    @login_manager.user_loader
    def load_user(user_id):
        try:
            return User.query.get(int(user_id))
        except (ValueError, TypeError):
            return None

    # Context processors
    @app.context_processor
    def inject_global_data():
        return {
            'current_year': datetime.utcnow().year,
            'app_name': app.config.get('APP_NAME', 'AllerGuard'),
            'app_version': app.config.get('VERSION', '1.0.0')
        }

    # Security response headers
    @app.after_request
    def set_security_headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'SAMEORIGIN'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        # Prevent caching for sensitive authenticated routes
        if 'Cache-Control' not in response.headers:
            response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        return response

    # Register blueprints
    from app.main import main_bp
    from app.auth import auth_bp
    from app.profile import profile_bp
    from app.screening import screening_bp
    from app.journal import journal_bp
    from app.environmental import environmental_bp
    from app.history import history_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(profile_bp, url_prefix='/profile')
    app.register_blueprint(screening_bp, url_prefix='/screen')
    app.register_blueprint(journal_bp, url_prefix='/journal')
    app.register_blueprint(environmental_bp, url_prefix='/environmental')
    app.register_blueprint(history_bp, url_prefix='/history')

    # Register error handlers
    register_error_handlers(app)

    return app

def register_error_handlers(app):
    """Centralized error handling with user-friendly templates and JSON support."""
    @app.errorhandler(400)
    def bad_request_error(error):
        if hasattr(error, 'description') and error.description:
            msg = str(error.description)
        else:
            msg = "The request could not be processed due to invalid syntax or parameters."
        return render_template('errors/400.html', error_message=msg), 400

    @app.errorhandler(403)
    def forbidden_error(error):
        return render_template('errors/403.html'), 403

    @app.errorhandler(404)
    def not_found_error(error):
        return render_template('errors/404.html'), 404

    @app.errorhandler(413)
    def file_too_large_error(error):
        return render_template('errors/400.html', error_message="Uploaded file exceeds the maximum 10MB limit."), 413

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template('errors/500.html'), 500
