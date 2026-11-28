from app.models.screening import Screening, ScreeningMatch
from app.extensions import db

def test_history_search_and_filters(auth_client_a, user_a):
    s1 = Screening(
        user_id=user_a.id,
        screening_type='food',
        product_name='Crunchy Peanut Butter Granola',
        raw_input_text='Oats, peanuts, sugar',
        risk_level='high_risk'
    )
    s2 = Screening(
        user_id=user_a.id,
        screening_type='cosmetics',
        product_name='Soothing Aloe Vera Lotion',
        raw_input_text='Aqua, aloe barbadensis, phenoxyethanol',
        risk_level='none_detected'
    )
    s3 = Screening(
        user_id=user_a.id,
        screening_type='medication',
        product_name='Pain Relief Tablet',
        raw_input_text='Ibuprofen 200mg',
        risk_level='warning'
    )
    db.session.add_all([s1, s2, s3])
    db.session.commit()

    # Search for "Granola"
    resp = auth_client_a.get('/history/?q=Granola')
    assert resp.status_code == 200
    assert b"Crunchy Peanut Butter Granola" in resp.data
    assert b"Soothing Aloe Vera Lotion" not in resp.data

    # Filter by cosmetics
    resp_cosmetics = auth_client_a.get('/history/?type=cosmetics')
    assert resp_cosmetics.status_code == 200
    assert b"Soothing Aloe Vera Lotion" in resp_cosmetics.data
    assert b"Crunchy Peanut Butter Granola" not in resp_cosmetics.data

    # Filter by risk level 'high_risk'
    resp_risk = auth_client_a.get('/history/?risk=high_risk')
    assert resp_risk.status_code == 200
    assert b"Crunchy Peanut Butter Granola" in resp_risk.data
    assert b"Pain Relief Tablet" not in resp_risk.data

def test_history_csv_export(auth_client_a, user_a):
    s = Screening(
        user_id=user_a.id,
        screening_type='food',
        product_name='Export Snack',
        raw_input_text='Ingredients text',
        risk_level='warning',
        summary='Flagged 1 warning'
    )
    db.session.add(s)
    db.session.commit()

    resp = auth_client_a.get('/history/export')
    assert resp.status_code == 200
    assert resp.headers['Content-Type'].startswith('text/csv')
    assert b"Export Snack" in resp.data
    assert b"warning" in resp.data
