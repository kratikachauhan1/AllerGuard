from app.extensions import db
from app.models.allergy import AllergyCategory, Allergen, UserAllergy
from app.models.screening import Screening, ScreeningMatch
from app.models.journal import JournalEntry

def test_user_a_cannot_access_user_b_screening(auth_client_a, user_b):
    # Create screening owned strictly by User B
    screening_b = Screening(
        user_id=user_b.id,
        screening_type='food',
        product_name='User B Private Item',
        raw_input_text='Private ingredients',
        risk_level='none_detected'
    )
    db.session.add(screening_b)
    db.session.commit()

    # User A tries to view User B's screening detail
    response = auth_client_a.get(f'/history/{screening_b.id}')
    assert response.status_code == 403

def test_user_a_cannot_delete_user_b_screening(auth_client_a, user_b):
    screening_b = Screening(
        user_id=user_b.id,
        screening_type='food',
        product_name='User B Keep Safe',
        raw_input_text='Safe ingredients',
        risk_level='none_detected'
    )
    db.session.add(screening_b)
    db.session.commit()

    response = auth_client_a.post(f'/history/delete/{screening_b.id}')
    assert response.status_code == 403

    # Verify record was not deleted
    assert Screening.query.get(screening_b.id) is not None

def test_user_a_cannot_edit_user_b_allergy(auth_client_a, user_b):
    food_cat = AllergyCategory.query.filter_by(code='food').first()
    allergy_b = UserAllergy(
        user_id=user_b.id,
        category_id=food_cat.id,
        custom_name='User B Secret Trigger'
    )
    db.session.add(allergy_b)
    db.session.commit()

    response = auth_client_a.post(f'/profile/edit/{allergy_b.id}', data={
        'category_id': food_cat.id,
        'custom_name': 'Hacked Trigger'
    })
    assert response.status_code == 403

    db.session.refresh(allergy_b)
    assert allergy_b.custom_name == 'User B Secret Trigger'

def test_user_a_cannot_delete_user_b_journal_entry(auth_client_a, user_b):
    entry_b = JournalEntry(
        user_id=user_b.id,
        symptoms='Private headache',
        category='general'
    )
    db.session.add(entry_b)
    db.session.commit()

    response = auth_client_a.post(f'/journal/delete/{entry_b.id}')
    assert response.status_code == 403
    assert JournalEntry.query.get(entry_b.id) is not None

def test_open_redirect_protection(client, user_a):
    # Attempt redirect to malicious external site
    response = client.post('/auth/login?next=https://attacker-site.com/steal', data={
        'email': 'alice@test.com',
        'password': 'Password123!'
    })

    assert response.status_code == 302
    # Ensure it did NOT redirect to external domain
    assert not response.headers['Location'].startswith('https://attacker-site.com')
