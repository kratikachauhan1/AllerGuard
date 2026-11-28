from flask import Blueprint, render_template, redirect, url_for, flash, abort, request
from flask_login import login_required, current_user
from app.extensions import db
from app.models.journal import JournalEntry
from app.journal.forms import JournalEntryForm

journal_bp = Blueprint('journal', __name__)

@journal_bp.route('/')
@login_required
def index():
    entries = JournalEntry.query.filter_by(user_id=current_user.id).order_by(JournalEntry.entry_date.desc(), JournalEntry.created_at.desc()).all()
    return render_template('journal/index.html', entries=entries, total_count=len(entries))

@journal_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    form = JournalEntryForm()
    if form.validate_on_submit():
        entry = JournalEntry(
            user_id=current_user.id,
            entry_date=form.entry_date.data,
            category=form.category.data,
            suspected_triggers=form.suspected_triggers.data.strip() if form.suspected_triggers.data else None,
            symptoms=form.symptoms.data.strip(),
            severity=form.severity.data,
            notes=form.notes.data.strip() if form.notes.data else None
        )
        db.session.add(entry)
        db.session.commit()
        flash("Journal entry recorded successfully.", "success")
        return redirect(url_for('journal.index'))

    return render_template('journal/add.html', form=form)

@journal_bp.route('/edit/<int:entry_id>', methods=['GET', 'POST'])
@login_required
def edit(entry_id):
    entry = JournalEntry.query.get_or_404(entry_id)
    if entry.user_id != current_user.id:
        abort(403)

    form = JournalEntryForm()
    if form.validate_on_submit():
        entry.entry_date = form.entry_date.data
        entry.category = form.category.data
        entry.suspected_triggers = form.suspected_triggers.data.strip() if form.suspected_triggers.data else None
        entry.symptoms = form.symptoms.data.strip()
        entry.severity = form.severity.data
        entry.notes = form.notes.data.strip() if form.notes.data else None

        db.session.commit()
        flash("Journal entry updated successfully.", "success")
        return redirect(url_for('journal.index'))

    elif request.method == 'GET':
        form.entry_date.data = entry.entry_date
        form.category.data = entry.category
        form.suspected_triggers.data = entry.suspected_triggers
        form.symptoms.data = entry.symptoms
        form.severity.data = entry.severity
        form.notes.data = entry.notes

    return render_template('journal/edit.html', form=form, entry=entry)

@journal_bp.route('/delete/<int:entry_id>', methods=['POST'])
@login_required
def delete(entry_id):
    entry = JournalEntry.query.get_or_404(entry_id)
    if entry.user_id != current_user.id:
        abort(403)

    db.session.delete(entry)
    db.session.commit()
    flash("Journal entry removed.", "info")
    return redirect(url_for('journal.index'))
