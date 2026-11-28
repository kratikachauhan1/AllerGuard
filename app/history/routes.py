import csv
import io
from flask import Blueprint, render_template, request, flash, redirect, url_for, abort, Response
from flask_login import login_required, current_user
from sqlalchemy.orm import selectinload
from app.extensions import db
from app.models.screening import Screening

history_bp = Blueprint('history', __name__)

@history_bp.route('/')
@login_required
def index():
    page = request.args.get('page', 1, type=int)
    search_q = request.args.get('q', '').strip()
    type_filter = request.args.get('type', '').strip()
    risk_filter = request.args.get('risk', '').strip()

    query = Screening.query.options(selectinload(Screening.matches)).filter_by(user_id=current_user.id)

    if search_q:
        search_fmt = f"%{search_q}%"
        query = query.filter(
            (Screening.product_name.ilike(search_fmt)) |
            (Screening.raw_input_text.ilike(search_fmt))
        )

    if type_filter and type_filter in ['food', 'cosmetics', 'medication']:
        query = query.filter(Screening.screening_type == type_filter)

    if risk_filter and risk_filter in ['none_detected', 'warning', 'high_risk']:
        query = query.filter(Screening.risk_level == risk_filter)

    pagination = query.order_by(Screening.created_at.desc()).paginate(page=page, per_page=10, error_out=False)

    return render_template(
        'history/index.html',
        screenings=pagination.items,
        pagination=pagination,
        search_q=search_q,
        type_filter=type_filter,
        risk_filter=risk_filter
    )

@history_bp.route('/<int:screening_id>')
@login_required
def detail(screening_id):
    screening = Screening.query.options(selectinload(Screening.matches)).filter_by(id=screening_id).first_or_404()
    if screening.user_id != current_user.id:
        abort(403)

    return render_template('history/detail.html', screening=screening)

@history_bp.route('/delete/<int:screening_id>', methods=['POST'])
@login_required
def delete(screening_id):
    screening = Screening.query.get_or_404(screening_id)
    if screening.user_id != current_user.id:
        abort(403)

    name = screening.product_name or f"Screening #{screening.id}"
    db.session.delete(screening)
    db.session.commit()
    flash(f"Removed '{name}' from screening history.", "info")
    return redirect(url_for('history.index'))

@history_bp.route('/export')
@login_required
def export():
    """Generates a downloadable CSV export of the user's screening history."""
    screenings = Screening.query.filter_by(user_id=current_user.id).order_by(Screening.created_at.desc()).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'Date', 'Type', 'Product Name', 'Risk Level', 'Summary', 'Matched Allergen Count'])

    for s in screenings:
        writer.writerow([
            s.id,
            s.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            s.screening_type,
            s.product_name or '',
            s.risk_level,
            s.summary or '',
            len(s.matches)
        ])

    csv_data = output.getvalue()
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-disposition": "attachment; filename=allerguard_history.csv"}
    )
