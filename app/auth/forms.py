from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Email, Length, EqualTo, ValidationError
from app.models.user import User

class RegistrationForm(FlaskForm):
    name = StringField('Full Name', validators=[
        DataRequired(message="Name is required."),
        Length(min=2, max=100, message="Name must be between 2 and 100 characters.")
    ])
    email = StringField('Email Address', validators=[
        DataRequired(message="Email is required."),
        Email(message="Please enter a valid email address."),
        Length(max=120)
    ])
    password = PasswordField('Password', validators=[
        DataRequired(message="Password is required."),
        Length(min=8, message="Password must be at least 8 characters long.")
    ])
    confirm_password = PasswordField('Confirm Password', validators=[
        DataRequired(message="Please confirm your password."),
        EqualTo('password', message="Passwords do not match.")
    ])
    consent = BooleanField('I understand AllerGuard provides informational screening and not medical advice.', validators=[
        DataRequired(message="You must acknowledge the terms to register.")
    ])
    submit = SubmitField('Create Account')

    def validate_email(self, field):
        normalized_email = field.data.strip().lower()
        if User.query.filter_by(email=normalized_email).first():
            raise ValidationError("An account with this email address already exists.")


class LoginForm(FlaskForm):
    email = StringField('Email Address', validators=[
        DataRequired(message="Email is required."),
        Email(message="Please enter a valid email address.")
    ])
    password = PasswordField('Password', validators=[
        DataRequired(message="Password is required.")
    ])
    remember_me = BooleanField('Remember Me')
    submit = SubmitField('Log In')


class PasswordChangeForm(FlaskForm):
    current_password = PasswordField('Current Password', validators=[
        DataRequired(message="Current password is required.")
    ])
    new_password = PasswordField('New Password', validators=[
        DataRequired(message="New password is required."),
        Length(min=8, message="Password must be at least 8 characters long.")
    ])
    confirm_new_password = PasswordField('Confirm New Password', validators=[
        DataRequired(message="Please confirm your new password."),
        EqualTo('new_password', message="New passwords do not match.")
    ])
    submit = SubmitField('Update Password')


class AccountUpdateForm(FlaskForm):
    name = StringField('Full Name', validators=[
        DataRequired(message="Name is required."),
        Length(min=2, max=100)
    ])
    emergency_contact_name = StringField('Emergency Contact Name', validators=[
        Length(max=100)
    ])
    emergency_contact_phone = StringField('Emergency Contact Phone', validators=[
        Length(max=50)
    ])
    bio = TextAreaField('About You', validators=[
        Length(max=500)
    ])
    general_notes = TextAreaField('Medical / Allergy Notes for First Responders', validators=[
        Length(max=1000)
    ])
    submit = SubmitField('Save Changes')


class AccountDeleteForm(FlaskForm):
    confirm_email = StringField('Type your email to confirm deletion', validators=[
        DataRequired(message="Confirmation email is required.")
    ])
    password = PasswordField('Password', validators=[
        DataRequired(message="Password is required to delete your account.")
    ])
    submit = SubmitField('Permanently Delete My Account')
