import pytest
import sys
from pathlib import Path

# Ensure project root is in python path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app, db
from app.models.user import User, UserProfile
from app.models.allergy import AllergyCategory, Allergen, UserAllergy
from app.services.knowledge_base import seed_default_knowledge_base

@pytest.fixture
def app():
    app = create_app('testing')
    with app.app_context():
        db.create_all()
        seed_default_knowledge_base(db.session)
        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def runner(app):
    return app.test_cli_runner()

@pytest.fixture
def user_a(app):
    user = User(name="Alice Test", email="alice@test.com")
    user.set_password("Password123!")
    db.session.add(user)
    db.session.flush()
    profile = UserProfile(user_id=user.id, emergency_contact_name="Bob Test", emergency_contact_phone="555-0100")
    db.session.add(profile)
    db.session.commit()
    return user

@pytest.fixture
def user_b(app):
    user = User(name="Charlie Test", email="charlie@test.com")
    user.set_password("Password123!")
    db.session.add(user)
    db.session.flush()
    profile = UserProfile(user_id=user.id)
    db.session.add(profile)
    db.session.commit()
    return user

@pytest.fixture
def auth_client_a(client, user_a):
    """Client logged in as User A."""
    client.post('/auth/login', data={
        'email': 'alice@test.com',
        'password': 'Password123!'
    }, follow_redirects=True)
    return client

@pytest.fixture
def auth_client_b(client, user_b):
    """Client logged in as User B."""
    client.post('/auth/login', data={
        'email': 'charlie@test.com',
        'password': 'Password123!'
    }, follow_redirects=True)
    return client
