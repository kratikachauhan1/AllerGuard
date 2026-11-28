import os
import io
from PIL import Image
from app.services.ocr_engine import OCREngine
from app.models.user import User, UserProfile
from app.models.allergy import AllergyCategory, UserAllergy
from app.extensions import db

def test_healthz_endpoint(client):
    response = client.get('/healthz')
    assert response.status_code == 200
    data = response.get_json()
    assert data['status'] == 'healthy'
    assert data['database'] == 'connected'
    assert data['app'] == 'AllerGuard'

def test_ocr_validate_image_format(tmp_path):
    # 1. Test unsupported file format
    txt_file = tmp_path / "test.txt"
    txt_file.write_text("not an image")
    is_valid, msg = OCREngine.validate_image(str(txt_file))
    assert is_valid is False
    assert "Unsupported file type" in msg

    # 2. Test valid PNG image
    img_file = tmp_path / "valid.png"
    img = Image.new('RGB', (200, 100), color=(255, 255, 255))
    img.save(str(img_file))
    is_valid, msg = OCREngine.validate_image(str(img_file))
    assert is_valid is True
    assert "Valid image" in msg

def test_account_deletion_cleans_cascade_records(auth_client_a, user_a):
    user_id = user_a.id
    food_cat = AllergyCategory.query.filter_by(code='food').first()
    ua = UserAllergy(user_id=user_id, category_id=food_cat.id, custom_name="To Delete Allergy")
    db.session.add(ua)
    db.session.commit()

    # Perform account deletion with correct email and password
    response = auth_client_a.post('/auth/delete-account', data={
        'confirm_email': 'alice@test.com',
        'password': 'Password123!'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b"permanently deleted" in response.data

    # Verify user, profile, and user allergies are gone
    assert User.query.get(user_id) is None
    assert UserProfile.query.filter_by(user_id=user_id).first() is None
    assert UserAllergy.query.filter_by(user_id=user_id).first() is None
