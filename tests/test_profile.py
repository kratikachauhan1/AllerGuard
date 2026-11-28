from app.models.allergy import AllergyCategory, Allergen, UserAllergy
from app.extensions import db

def test_profile_add_standard_allergy(auth_client_a, user_a):
    food_cat = AllergyCategory.query.filter_by(code='food').first()
    peanut = Allergen.query.filter_by(category_id=food_cat.id, canonical_name='Peanut').first()

    response = auth_client_a.post('/profile/add', data={
        'category_id': food_cat.id,
        'allergen_id': peanut.id,
        'custom_name': '',
        'severity': 'anaphylactic',
        'is_diagnosed': 'y',
        'reaction_history': 'Throat tightness and hives',
        'notes': 'Carries two EpiPens'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b"Peanut" in response.data

    user_allergy = UserAllergy.query.filter_by(user_id=user_a.id, allergen_id=peanut.id).first()
    assert user_allergy is not None
    assert user_allergy.severity == 'anaphylactic'
    assert user_allergy.is_diagnosed is True
    assert user_allergy.display_name == 'Peanut'

def test_profile_add_custom_allergy(auth_client_a, user_a):
    custom_cat = AllergyCategory.query.filter_by(code='custom').first()

    response = auth_client_a.post('/profile/add', data={
        'category_id': custom_cat.id,
        'allergen_id': 0, # Unlisted
        'custom_name': 'Kiwi Fruit',
        'severity': 'moderate',
        'reaction_history': 'Oral itching',
        'notes': ''
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b"Kiwi Fruit" in response.data

    user_allergy = UserAllergy.query.filter_by(user_id=user_a.id, custom_name='Kiwi Fruit').first()
    assert user_allergy is not None
    assert user_allergy.display_name == 'Kiwi Fruit'

def test_profile_edit_allergy(auth_client_a, user_a):
    food_cat = AllergyCategory.query.filter_by(code='food').first()
    egg = Allergen.query.filter_by(category_id=food_cat.id, canonical_name='Egg').first()

    allergy = UserAllergy(
        user_id=user_a.id,
        category_id=food_cat.id,
        allergen_id=egg.id,
        severity='mild'
    )
    db.session.add(allergy)
    db.session.commit()

    # Edit severity to severe
    response = auth_client_a.post(f'/profile/edit/{allergy.id}', data={
        'category_id': food_cat.id,
        'allergen_id': egg.id,
        'custom_name': '',
        'severity': 'severe',
        'reaction_history': 'Updated reaction description'
    }, follow_redirects=True)

    assert response.status_code == 200
    db.session.refresh(allergy)
    assert allergy.severity == 'severe'
    assert allergy.reaction_history == 'Updated reaction description'

def test_profile_delete_allergy(auth_client_a, user_a):
    food_cat = AllergyCategory.query.filter_by(code='food').first()
    soy = Allergen.query.filter_by(category_id=food_cat.id, canonical_name='Soy').first()

    allergy = UserAllergy(
        user_id=user_a.id,
        category_id=food_cat.id,
        allergen_id=soy.id
    )
    db.session.add(allergy)
    db.session.commit()

    allergy_id = allergy.id
    response = auth_client_a.post(f'/profile/delete/{allergy_id}', follow_redirects=True)
    assert response.status_code == 200

    deleted = UserAllergy.query.get(allergy_id)
    assert deleted is None

def test_profile_toggle_api_add_and_remove(auth_client_a, user_a):
    food_cat = AllergyCategory.query.filter_by(code='food').first()
    alg = Allergen.query.filter_by(category_id=food_cat.id).first()

    # Toggle ON
    res_on = auth_client_a.post('/profile/api/toggle', json={'allergen_id': alg.id})
    assert res_on.status_code == 200
    data_on = res_on.get_json()
    assert data_on['success'] is True
    assert data_on['action'] == 'added'

    exists = UserAllergy.query.filter_by(user_id=user_a.id, allergen_id=alg.id).first()
    assert exists is not None

    # Toggle OFF
    res_off = auth_client_a.post('/profile/api/toggle', json={'allergen_id': alg.id})
    assert res_off.status_code == 200
    data_off = res_off.get_json()
    assert data_off['success'] is True
    assert data_off['action'] == 'removed'

    removed = UserAllergy.query.filter_by(user_id=user_a.id, allergen_id=alg.id).first()
    assert removed is None

def test_profile_prevent_duplicate_allergy(auth_client_a, user_a):
    food_cat = AllergyCategory.query.filter_by(code='food').first()
    fish = Allergen.query.filter_by(category_id=food_cat.id, canonical_name='Fish').first()

    # Add first time
    r1 = auth_client_a.post('/profile/add', data={
        'category_id': food_cat.id,
        'allergen_id': fish.id,
        'severity': 'severe'
    }, follow_redirects=True)
    assert r1.status_code == 200

    # Add second time
    r2 = auth_client_a.post('/profile/add', data={
        'category_id': food_cat.id,
        'allergen_id': fish.id,
        'severity': 'moderate'
    }, follow_redirects=True)
    assert r2.status_code == 200

    # Verify only 1 record exists
    count = UserAllergy.query.filter_by(user_id=user_a.id, allergen_id=fish.id).count()
    assert count == 1
