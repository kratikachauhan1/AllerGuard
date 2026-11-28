import os
import uuid
from werkzeug.utils import secure_filename
from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify, current_app, session
from flask_login import current_user
from sqlalchemy.orm import selectinload
from app.extensions import db
from app.models.screening import Screening, ScreeningMatch
from app.models.allergy import UserAllergy
from app.services.food_screener import FoodScreener
from app.services.cosmetic_screener import CosmeticScreener
from app.services.medication_screener import MedicationScreener
from app.services.ocr_engine import OCREngine
from app.screening.forms import FoodScreeningForm, CosmeticScreeningForm, MedicationScreeningForm

screening_bp = Blueprint('screening', __name__)

def save_uploaded_image(file_storage):
    """Saves file with randomized secure filename in configured upload directory."""
    if not file_storage or not file_storage.filename:
        return None
    ext = os.path.splitext(secure_filename(file_storage.filename))[1].lower()
    random_name = f"{uuid.uuid4().hex}{ext}"
    dest_path = os.path.join(current_app.config['UPLOAD_FOLDER'], random_name)
    file_storage.save(dest_path)
    return dest_path

@screening_bp.route('/food', methods=['GET', 'POST'])
def food():
    form = FoodScreeningForm()
    result = None
    ocr_notice = None

    if form.validate_on_submit():
        raw_text = (form.ingredient_text.data or "").strip()
        image_path = None
        ocr_confidence = None

        # Check for image upload
        if form.label_image.data and hasattr(form.label_image.data, 'filename') and form.label_image.data.filename:
            image_path = save_uploaded_image(form.label_image.data)
            if image_path:
                ocr_res = OCREngine.extract_text(image_path)
                ocr_notice = ocr_res.get('message')
                if ocr_res.get('success') and ocr_res.get('text'):
                    # If raw_text was blank, populate from OCR
                    if not raw_text:
                        raw_text = ocr_res['text']
                        form.ingredient_text.data = raw_text
                    ocr_confidence = ocr_res.get('confidence')

        if not raw_text:
            flash("Please enter ingredients text or upload a clear label image.", "warning")
            return render_template('screening/food.html', form=form, result=result, ocr_notice=ocr_notice)

        # Retrieve user allergies if authenticated
        user_allergies = []
        if current_user.is_authenticated:
            user_allergies = UserAllergy.query.options(selectinload(UserAllergy.category)).filter_by(user_id=current_user.id).all()

        # Parse guest custom targets
        guest_targets = []
        if form.guest_targets.data:
            guest_targets = [t.strip() for t in form.guest_targets.data.split(',') if t.strip()]

        # Execute screening
        result = FoodScreener.screen(
            raw_text=raw_text,
            user_allergies=user_allergies,
            guest_targets=guest_targets
        )

        # If authenticated, persist to database
        if current_user.is_authenticated:
            product_name = form.product_name.data.strip() if form.product_name.data else "Unnamed Food Product"
            screening = Screening(
                user_id=current_user.id,
                screening_type='food',
                product_name=product_name,
                raw_input_text=raw_text,
                image_path=image_path,
                ocr_confidence=ocr_confidence,
                risk_level=result['risk_level'],
                summary=result['summary']
            )
            db.session.add(screening)
            db.session.flush()

            for match in result['matches']:
                sm = ScreeningMatch(
                    screening_id=screening.id,
                    matched_term=match['matched_term'],
                    matched_allergen_name=match['matched_allergen_name'],
                    category=match['category'],
                    match_type=match['match_type'],
                    severity=match['severity'],
                    explanation=match['explanation']
                )
                db.session.add(sm)

            db.session.commit()
            flash("Screening result saved to your personal history.", "success")
        else:
            session['last_screening'] = {
                'type': 'food',
                'product_name': form.product_name.data or "Food Item",
                'result': result
            }

    return render_template('screening/food.html', form=form, result=result, ocr_notice=ocr_notice)

@screening_bp.route('/cosmetics', methods=['GET', 'POST'])
def cosmetics():
    form = CosmeticScreeningForm()
    result = None
    ocr_notice = None

    if form.validate_on_submit():
        raw_text = (form.ingredient_text.data or "").strip()
        image_path = None
        ocr_confidence = None

        if form.label_image.data and hasattr(form.label_image.data, 'filename') and form.label_image.data.filename:
            image_path = save_uploaded_image(form.label_image.data)
            if image_path:
                ocr_res = OCREngine.extract_text(image_path)
                ocr_notice = ocr_res.get('message')
                if ocr_res.get('success') and ocr_res.get('text'):
                    if not raw_text:
                        raw_text = ocr_res['text']
                        form.ingredient_text.data = raw_text
                    ocr_confidence = ocr_res.get('confidence')

        if not raw_text:
            flash("Please enter formulation ingredients or upload packaging.", "warning")
            return render_template('screening/cosmetics.html', form=form, result=result, ocr_notice=ocr_notice)

        user_allergies = []
        if current_user.is_authenticated:
            user_allergies = UserAllergy.query.options(selectinload(UserAllergy.category)).filter_by(user_id=current_user.id).all()

        guest_targets = []
        if form.guest_targets.data:
            guest_targets = [t.strip() for t in form.guest_targets.data.split(',') if t.strip()]

        result = CosmeticScreener.screen(
            raw_text=raw_text,
            user_allergies=user_allergies,
            guest_targets=guest_targets
        )

        if current_user.is_authenticated:
            product_name = form.product_name.data.strip() if form.product_name.data else "Unnamed Cosmetic Formulation"
            screening = Screening(
                user_id=current_user.id,
                screening_type='cosmetics',
                product_name=product_name,
                raw_input_text=raw_text,
                image_path=image_path,
                ocr_confidence=ocr_confidence,
                risk_level=result['risk_level'],
                summary=result['summary']
            )
            db.session.add(screening)
            db.session.flush()

            for match in result['matches']:
                sm = ScreeningMatch(
                    screening_id=screening.id,
                    matched_term=match['matched_term'],
                    matched_allergen_name=match['matched_allergen_name'],
                    category=match['category'],
                    match_type=match['match_type'],
                    severity=match['severity'],
                    explanation=match['explanation']
                )
                db.session.add(sm)

            db.session.commit()
            flash("Cosmetic screening saved to your personal history.", "success")
        else:
            session['last_screening'] = {
                'type': 'cosmetics',
                'product_name': form.product_name.data or "Cosmetic Item",
                'result': result
            }

    return render_template('screening/cosmetics.html', form=form, result=result, ocr_notice=ocr_notice)

@screening_bp.route('/medications', methods=['GET', 'POST'])
def medications():
    form = MedicationScreeningForm()
    result = None
    ocr_notice = None

    if form.validate_on_submit():
        raw_text = (form.active_ingredients.data or "").strip()
        image_path = None
        ocr_confidence = None

        if form.label_image.data and hasattr(form.label_image.data, 'filename') and form.label_image.data.filename:
            image_path = save_uploaded_image(form.label_image.data)
            if image_path:
                ocr_res = OCREngine.extract_text(image_path)
                ocr_notice = ocr_res.get('message')
                if ocr_res.get('success') and ocr_res.get('text'):
                    if not raw_text:
                        raw_text = ocr_res['text']
                        form.active_ingredients.data = raw_text
                    ocr_confidence = ocr_res.get('confidence')

        if not raw_text:
            flash("Please enter medicine active ingredients or drug compounds.", "warning")
            return render_template('screening/medications.html', form=form, result=result, ocr_notice=ocr_notice)

        user_allergies = []
        if current_user.is_authenticated:
            user_allergies = UserAllergy.query.options(selectinload(UserAllergy.category)).filter_by(user_id=current_user.id).all()

        guest_targets = []
        if form.guest_targets.data:
            guest_targets = [t.strip() for t in form.guest_targets.data.split(',') if t.strip()]

        result = MedicationScreener.screen(
            raw_text=raw_text,
            user_allergies=user_allergies,
            guest_targets=guest_targets
        )

        if current_user.is_authenticated:
            product_name = form.medicine_name.data.strip() if form.medicine_name.data else "Unnamed Medication"
            screening = Screening(
                user_id=current_user.id,
                screening_type='medication',
                product_name=product_name,
                raw_input_text=raw_text,
                image_path=image_path,
                ocr_confidence=ocr_confidence,
                risk_level=result['risk_level'],
                summary=result['summary']
            )
            db.session.add(screening)
            db.session.flush()

            for match in result['matches']:
                sm = ScreeningMatch(
                    screening_id=screening.id,
                    matched_term=match['matched_term'],
                    matched_allergen_name=match['matched_allergen_name'],
                    category=match['category'],
                    match_type=match['match_type'],
                    severity=match['severity'],
                    explanation=match['explanation']
                )
                db.session.add(sm)

            db.session.commit()
            flash("Medication screening logged to your personal history.", "success")
        else:
            session['last_screening'] = {
                'type': 'medication',
                'product_name': form.medicine_name.data or "Medication",
                'result': result
            }

    return render_template('screening/medications.html', form=form, result=result, ocr_notice=ocr_notice)

@screening_bp.route('/api/ocr', methods=['POST'])
def api_ocr():
    """Async endpoint for immediate OCR text extraction from uploaded images."""
    if 'image' not in request.files:
        return jsonify({'success': False, 'message': 'No image file uploaded.'}), 400

    file = request.files['image']
    if not file or not file.filename:
        return jsonify({'success': False, 'message': 'Empty file selected.'}), 400

    saved_path = save_uploaded_image(file)
    if not saved_path:
        return jsonify({'success': False, 'message': 'Failed to save temporary file.'}), 500

    ocr_res = OCREngine.extract_text(saved_path)
    return jsonify(ocr_res)
