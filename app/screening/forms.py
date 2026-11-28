from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, TextAreaField, SubmitField
from wtforms.validators import Length, Optional

class FoodScreeningForm(FlaskForm):
    product_name = StringField('Product Name (Optional)', validators=[
        Length(max=200, message="Product name cannot exceed 200 characters.")
    ])
    ingredient_text = TextAreaField('Ingredient List Text', validators=[
        Length(max=10000, message="Text exceeds maximum length.")
    ])
    label_image = FileField('Upload Label Image (Optional)', validators=[
        FileAllowed(['jpg', 'jpeg', 'png', 'webp'], 'Allowed image formats: JPG, PNG, WebP')
    ])
    guest_targets = StringField('Guest Custom Triggers (Optional, comma-separated)', validators=[
        Length(max=255, message="Custom triggers cannot exceed 255 characters.")
    ])
    submit = SubmitField('Screen Ingredients')


class CosmeticScreeningForm(FlaskForm):
    product_name = StringField('Cosmetic / Skincare Product Name', validators=[
        Length(max=200)
    ])
    ingredient_text = TextAreaField('INCI Formulation / Ingredients List', validators=[
        Length(max=10000)
    ])
    label_image = FileField('Upload Packaging Image (Optional)', validators=[
        FileAllowed(['jpg', 'jpeg', 'png', 'webp'], 'Allowed image formats: JPG, PNG, WebP')
    ])
    guest_targets = StringField('Guest Custom Triggers (Optional, comma-separated)', validators=[
        Length(max=255)
    ])
    submit = SubmitField('Screen Cosmetic Formulation')


class MedicationScreeningForm(FlaskForm):
    medicine_name = StringField('Medicine / Brand Name (e.g., Augmentin, Advil)', validators=[
        Length(max=200)
    ])
    active_ingredients = TextAreaField('Active Ingredients / Chemical Compounds', validators=[
        Length(max=5000)
    ])
    label_image = FileField('Upload Packaging / Leaflet Image (Optional)', validators=[
        FileAllowed(['jpg', 'jpeg', 'png', 'webp'], 'Allowed image formats: JPG, PNG, WebP')
    ])
    guest_targets = StringField('Guest Monitored Drug Triggers (Optional)', validators=[
        Length(max=255)
    ])
    submit = SubmitField('Screen Medication Ingredients')
