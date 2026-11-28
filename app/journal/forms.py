from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SelectField, DateField, SubmitField
from wtforms.validators import DataRequired, Length, Optional
from datetime import date

CATEGORY_CHOICES = [
    ('food', 'Food Reaction'),
    ('skin', 'Skin / Contact Flare-up'),
    ('medication', 'Medication Side Effect / Reaction'),
    ('environmental', 'Environmental Exposure'),
    ('general', 'General Discomfort / Unknown')
]

SEVERITY_CHOICES = [
    ('mild', 'Mild (Discomfort, minor itching, transient)'),
    ('moderate', 'Moderate (Noticeable rash, swelling, hives, gastrointestinal distress)'),
    ('severe', 'Severe (Acute reaction, required medication / clinical attention)')
]

class JournalEntryForm(FlaskForm):
    entry_date = DateField('Date of Reaction / Observation', default=date.today, validators=[DataRequired()])
    category = SelectField('Trigger Category', choices=CATEGORY_CHOICES, default='food')
    suspected_triggers = StringField('Suspected Products or Foods', validators=[
        Length(max=255, message="Max 255 characters.")
    ])
    symptoms = TextAreaField('Observed Symptoms', validators=[
        DataRequired(message="Please describe your symptoms."),
        Length(max=1000)
    ])
    severity = SelectField('Severity', choices=SEVERITY_CHOICES, default='moderate')
    notes = TextAreaField('Additional Observations / Actions Taken', validators=[
        Length(max=1000)
    ])
    submit = SubmitField('Save Journal Entry')
