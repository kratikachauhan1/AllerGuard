from urllib.parse import urlparse
from flask import Blueprint, render_template, redirect, url_for, flash, request, session
from flask_login import login_user, logout_user, current_user, login_required
from app.extensions import db
from app.models.user import User, UserProfile
from app.auth.forms import (
    RegistrationForm,
    LoginForm,
    PasswordChangeForm,
    AccountUpdateForm,
    AccountDeleteForm
)

auth_bp = Blueprint('auth', __name__)

def is_safe_redirect(target):
    """Prevents open redirect attacks by ensuring redirect is on-site."""
    if not target:
        return False
    ref_url = urlparse(request.host_url)
    test_url = urlparse(target)
    return test_url.scheme in ('', 'http', 'https') and ref_url.netloc == test_url.netloc or not test_url.netloc

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))

    form = RegistrationForm()
    if form.validate_on_submit():
        clean_email = form.email.data.strip().lower()
        user = User(
            name=form.name.data.strip(),
            email=clean_email
        )
        user.set_password(form.password.data)

        db.session.add(user)
        db.session.flush()

        # Initialize profile
        profile = UserProfile(user_id=user.id)
        db.session.add(profile)
        db.session.commit()

        login_user(user)
        flash(f"Welcome to AllerGuard, {user.name}! Your account has been created.", "success")
        return redirect(url_for('main.dashboard'))

    return render_template('auth/register.html', form=form)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))

    form = LoginForm()
    if form.validate_on_submit():
        clean_email = form.email.data.strip().lower()
        user = User.query.filter_by(email=clean_email).first()

        if user and user.check_password(form.password.data):
            if not user.is_active:
                flash("This account is currently deactivated.", "danger")
                return render_template('auth/login.html', form=form)

            login_user(user, remember=form.remember_me.data)
            flash(f"Welcome back, {user.name}!", "success")

            next_page = request.args.get('next')
            if next_page and is_safe_redirect(next_page):
                return redirect(next_page)
            return redirect(url_for('main.dashboard'))
        else:
            flash("Invalid email or password. Please try again.", "danger")

    return render_template('auth/login.html', form=form)

@auth_bp.route('/logout', methods=['GET', 'POST'])
def logout():
    logout_user()
    session.clear()
    flash("You have been securely logged out.", "info")
    return redirect(url_for('main.index'))

@auth_bp.route('/account', methods=['GET', 'POST'])
@login_required
def account():
    form = AccountUpdateForm()
    profile = current_user.profile or UserProfile(user_id=current_user.id)

    if form.validate_on_submit():
        current_user.name = form.name.data.strip()
        profile.emergency_contact_name = form.emergency_contact_name.data.strip() if form.emergency_contact_name.data else None
        profile.emergency_contact_phone = form.emergency_contact_phone.data.strip() if form.emergency_contact_phone.data else None
        profile.bio = form.bio.data.strip() if form.bio.data else None
        profile.general_notes = form.general_notes.data.strip() if form.general_notes.data else None

        db.session.add(profile)
        db.session.commit()
        flash("Your account information has been updated successfully.", "success")
        return redirect(url_for('auth.account'))
    elif request.method == 'GET':
        form.name.data = current_user.name
        form.emergency_contact_name.data = profile.emergency_contact_name
        form.emergency_contact_phone.data = profile.emergency_contact_phone
        form.bio.data = profile.bio
        form.general_notes.data = profile.general_notes

    return render_template('auth/account.html', form=form, profile=profile)

@auth_bp.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    form = PasswordChangeForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.current_password.data):
            flash("Current password is incorrect.", "danger")
            return render_template('auth/change_password.html', form=form)

        current_user.set_password(form.new_password.data)
        db.session.commit()
        flash("Your password has been securely updated.", "success")
        return redirect(url_for('auth.account'))

    return render_template('auth/change_password.html', form=form)

@auth_bp.route('/delete-account', methods=['GET', 'POST'])
@login_required
def delete_account():
    form = AccountDeleteForm()
    if form.validate_on_submit():
        if form.confirm_email.data.strip().lower() != current_user.email.lower():
            flash("Confirmation email did not match your account email.", "danger")
            return render_template('auth/delete_account.html', form=form)

        if not current_user.check_password(form.password.data):
            flash("Incorrect password. Account deletion aborted.", "danger")
            return render_template('auth/delete_account.html', form=form)

        user_to_delete = current_user._get_current_object()
        logout_user()
        session.clear()

        db.session.delete(user_to_delete)
        db.session.commit()
        flash("Your account and all associated personal data have been permanently deleted.", "info")
        return redirect(url_for('main.index'))

    return render_template('auth/delete_account.html', form=form)
