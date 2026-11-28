from flask import Blueprint, render_template, redirect, url_for, flash, abort
from flask_login import login_required, current_user
from app.extensions import db
from app.models.journal import EnvironmentalLog
from app.environmental.forms import EnvironmentalLogForm

environmental_bp = Blueprint('environmental', __name__)

@environmental_bp.route('/')
@login_required
def index():
    logs = EnvironmentalLog.query.filter_by(user_id=current_user.id).order_by(EnvironmentalLog.log_date.desc(), EnvironmentalLog.created_at.desc()).all()
    return render_template('environmental/index.html', logs=logs, total_count=len(logs))

@environmental_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    form = EnvironmentalLogForm()
    if form.validate_on_submit():
        custom_name = form.custom_trigger_name.data.strip() if form.trigger_type.data == 'custom' and form.custom_trigger_name.data else None
        log = EnvironmentalLog(
            user_id=current_user.id,
            log_date=form.log_date.data,
            trigger_type=form.trigger_type.data,
            custom_trigger_name=custom_name,
            intensity=form.intensity.data,
            symptoms=form.symptoms.data.strip() if form.symptoms.data else None,
            notes=form.notes.data.strip() if form.notes.data else None
        )
        db.session.add(log)
        db.session.commit()
        flash("Environmental log saved.", "success")
        return redirect(url_for('environmental.index'))

    return render_template('environmental/add.html', form=form)

@environmental_bp.route('/delete/<int:log_id>', methods=['POST'])
@login_required
def delete(log_id):
    log = EnvironmentalLog.query.get_or_404(log_id)
    if log.user_id != current_user.id:
        abort(403)

    db.session.delete(log)
    db.session.commit()
    flash("Environmental log entry deleted.", "info")
    return redirect(url_for('environmental.index'))
