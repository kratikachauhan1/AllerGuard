from datetime import date
from app.models.journal import JournalEntry, EnvironmentalLog
from app.extensions import db

def test_journal_workflow(auth_client_a, user_a):
    # 1. Add journal entry
    response = auth_client_a.post('/journal/add', data={
        'entry_date': '2026-11-28',
        'category': 'food',
        'severity': 'moderate',
        'suspected_triggers': 'Walnut bread',
        'symptoms': 'Mild hives around lips',
        'notes': 'Antihistamine administered'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b"Journal entry recorded successfully" in response.data

    entry = JournalEntry.query.filter_by(user_id=user_a.id).first()
    assert entry is not None
    assert entry.suspected_triggers == 'Walnut bread'
    assert entry.severity == 'moderate'

    # 2. Edit entry
    edit_resp = auth_client_a.post(f'/journal/edit/{entry.id}', data={
        'entry_date': '2026-11-28',
        'category': 'food',
        'severity': 'severe',
        'suspected_triggers': 'Walnut bread (confirmed with packaging)',
        'symptoms': 'Lip swelling and hives',
        'notes': 'Resolved after 2 hours'
    }, follow_redirects=True)

    assert edit_resp.status_code == 200
    db.session.refresh(entry)
    assert entry.severity == 'severe'
    assert 'confirmed' in entry.suspected_triggers

    # 3. Delete entry
    del_resp = auth_client_a.post(f'/journal/delete/{entry.id}', follow_redirects=True)
    assert del_resp.status_code == 200
    assert JournalEntry.query.get(entry.id) is None

def test_environmental_workflow(auth_client_a, user_a):
    # 1. Add environmental log
    response = auth_client_a.post('/environmental/add', data={
        'log_date': '2026-11-28',
        'trigger_type': 'tree_pollen',
        'intensity': 'high',
        'symptoms': 'Nasal congestion and red eyes',
        'notes': 'High birch count reported'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b"Environmental log saved" in response.data

    log = EnvironmentalLog.query.filter_by(user_id=user_a.id).first()
    assert log is not None
    assert log.trigger_type == 'tree_pollen'
    assert log.intensity == 'high'

    # 2. Delete environmental log
    del_resp = auth_client_a.post(f'/environmental/delete/{log.id}', follow_redirects=True)
    assert del_resp.status_code == 200
    assert EnvironmentalLog.query.get(log.id) is None
