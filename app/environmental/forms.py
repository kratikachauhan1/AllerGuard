from flask_wtf import FlaskForm
from wtforms import StringField, SelectField, TextAreaField, DateField, SubmitField
from wtforms.validators import DataRequired, Length, Optional
from datetime import date

TRIGGER_CHOICES = [
    ('tree_pollen', 'Tree Pollen (Birch, Oak, Cedar)'),
    ('grass_pollen', 'Grass Pollen (Timothy, Rye)'),
    ('weed_pollen', 'Weed / Ragweed Pollen'),
    ('dust_mites', 'Dust Mites'),
    ('mold_spores', 'Mold Spores & Humidity'),
    ('pet_dander', 'Animal / Pet Dander'),
    ('air_quality', 'Smoke / Air Pollution / Smog'),
    ('custom', 'Custom Environmental Factor')
]

INTENSITY_CHOICES = [
    ('low', 'Low (Mild sniffles or clear eyes)'),
    ('moderate', 'Moderate (Frequent sneezing, itchy eyes/throat)'),
    ('high', 'High (Congestion, sinus pressure, eye irritation)'),
    ('severe', 'Severe (Wheezing, asthma trigger, fatigue)')
]

class EnvironmentalLogForm(FlaskForm):
    log_date = DateField('Log Date', default=date.today, validators=[DataRequired()])
    trigger_type = SelectField('Environmental Factor', choices=TRIGGER_CHOICES, default='tree_pollen')
    custom_trigger_name = StringField('Custom Factor Name (if custom)', validators=[Length(max=100)])
    intensity = SelectField('Exposure / Symptom Intensity', choices=INTENSITY_CHOICES, default='moderate')
    symptoms = StringField('Symptoms Experienced', validators=[Length(max=255)])
    notes = TextAreaField('Environmental Notes / Weather Conditions', validators=[Length(max=500)])
    submit = SubmitField('Record Environmental Log')
