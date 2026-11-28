from flask import Blueprint, render_template, jsonify
from flask_login import current_user, login_required
from sqlalchemy.orm import selectinload
from app.extensions import db
from app.models.user import User
from app.models.allergy import AllergyCategory, UserAllergy
from app.models.screening import Screening
from app.models.journal import JournalEntry, EnvironmentalLog

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    return render_template('index.html')

@main_bp.route('/dashboard')
@login_required
def dashboard():
    # Calculate real, non-fabricated metrics
    allergies = UserAllergy.query.options(selectinload(UserAllergy.category)).filter_by(user_id=current_user.id).all()
    screenings = Screening.query.options(selectinload(Screening.matches)).filter_by(user_id=current_user.id).order_by(Screening.created_at.desc()).limit(5).all()
    total_screenings = Screening.query.filter_by(user_id=current_user.id).count()
    journal_entries = JournalEntry.query.filter_by(user_id=current_user.id).order_by(JournalEntry.entry_date.desc()).limit(3).all()
    total_journal = JournalEntry.query.filter_by(user_id=current_user.id).count()
    total_environmental = EnvironmentalLog.query.filter_by(user_id=current_user.id).count()

    # Category counts
    category_counts = {
        'food': sum(1 for a in allergies if a.category and a.category.code == 'food'),
        'skin': sum(1 for a in allergies if a.category and a.category.code == 'skin'),
        'medication': sum(1 for a in allergies if a.category and a.category.code == 'medication'),
        'environmental': sum(1 for a in allergies if a.category and a.category.code == 'environmental'),
        'custom': sum(1 for a in allergies if a.category and a.category.code == 'custom')
    }

    # Profile completion score
    score = 25 # base for account creation
    if allergies:
        score += 35
    if current_user.profile and (current_user.profile.emergency_contact_name or current_user.profile.emergency_contact_phone):
        score += 20
    if current_user.profile and current_user.profile.bio:
        score += 10
    if total_screenings > 0:
        score += 10
    score = min(100, score)

    return render_template(
        'dashboard.html',
        total_allergies=len(allergies),
        category_counts=category_counts,
        recent_screenings=screenings,
        total_screenings=total_screenings,
        recent_journal=journal_entries,
        total_journal=total_journal,
        total_environmental=total_environmental,
        completion_score=score
    )

@main_bp.route('/about')
def about():
    return render_template('educational/about.html')

@main_bp.route('/faq')
def faq():
    return render_template('educational/faq.html')

@main_bp.route('/privacy')
def privacy():
    return render_template('educational/privacy.html')

@main_bp.route('/terms')
def terms():
    return render_template('educational/terms.html')

@main_bp.route('/responsible-use')
def responsible_use():
    return render_template('educational/responsible_use.html')

@main_bp.route('/healthz')
def healthz():
    """Health check endpoint for container orchestrators and monitoring systems."""
    try:
        # Check database connection
        db.session.execute(db.text('SELECT 1'))
        db_status = 'connected'
    except Exception as e:
        db_status = f'error: {str(e)}'

    status_code = 200 if db_status == 'connected' else 503
    return jsonify({
        'status': 'healthy' if status_code == 200 else 'unhealthy',
        'database': db_status,
        'app': 'AllerGuard',
        'version': '1.0.0'
    }), status_code
