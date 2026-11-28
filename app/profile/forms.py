from flask_wtf import FlaskForm
from wtforms import StringField, SelectField, BooleanField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Length, Optional

SEVERITY_CHOICES = [
    ('mild', 'Mild (Discomfort, minor itching)'),
    ('moderate', 'Moderate (Hives, localized swelling, rash)'),
    ('severe', 'Severe (Breathing difficulty, systemic reaction)'),
    ('anaphylactic', 'Anaphylactic (Life-threatening, requires epinephrine)')
]

class AllergyEntryForm(FlaskForm):
    category_id = SelectField('Category', coerce=int, validators=[DataRequired(message="Select an allergy category.")])
    allergen_id = SelectField('Standard Allergen', coerce=int, validators=[Optional()])
    custom_name = StringField('Custom Allergen / Trigger Name', validators=[
        Length(max=150, message="Trigger name cannot exceed 150 characters.")
    ])
    severity = SelectField('Reaction Severity', choices=SEVERITY_CHOICES, default='moderate')
    is_diagnosed = BooleanField('Medically Diagnosed (by an allergist/immunologist)')
    reaction_history = TextAreaField('Typical Reaction Symptoms', validators=[
        Length(max=500, message="Reaction history cannot exceed 500 characters.")
    ])
    notes = TextAreaField('Additional Personal Notes', validators=[
        Length(max=500, message="Notes cannot exceed 500 characters.")
    ])
    submit = SubmitField('Save to Profile')
