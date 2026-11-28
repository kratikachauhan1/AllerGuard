from app.models.user import User

def test_registration_success(client):
    response = client.post('/auth/register', data={
        'name': 'Jane Doe',
        'email': 'jane@example.com',
        'password': 'SecurePassword123',
        'confirm_password': 'SecurePassword123',
        'consent': 'y'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b"Welcome to AllerGuard" in response.data

    user = User.query.filter_by(email='jane@example.com').first()
    assert user is not None
    assert user.name == 'Jane Doe'
    assert user.check_password('SecurePassword123')
    assert not user.check_password('WrongPassword')

def test_registration_duplicate_email(client, user_a):
    response = client.post('/auth/register', data={
        'name': 'Duplicate Alice',
        'email': 'alice@test.com',
        'password': 'Password123!',
        'confirm_password': 'Password123!',
        'consent': 'y'
    }, follow_redirects=True)

    assert b"already exists" in response.data

def test_registration_password_mismatch(client):
    response = client.post('/auth/register', data={
        'name': 'Test User',
        'email': 'mismatch@example.com',
        'password': 'Password123!',
        'confirm_password': 'DifferentPassword456',
        'consent': 'y'
    }, follow_redirects=True)

    assert b"Passwords do not match" in response.data

def test_registration_weak_password(client):
    response = client.post('/auth/register', data={
        'name': 'Weak User',
        'email': 'weak@example.com',
        'password': 'short',
        'confirm_password': 'short',
        'consent': 'y'
    }, follow_redirects=True)

    assert b"Password must be at least 8 characters" in response.data

def test_login_success(client, user_a):
    response = client.post('/auth/login', data={
        'email': 'alice@test.com',
        'password': 'Password123!'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b"Welcome back, Alice Test" in response.data

def test_login_invalid_password(client, user_a):
    response = client.post('/auth/login', data={
        'email': 'alice@test.com',
        'password': 'WrongPassword999'
    }, follow_redirects=True)

    assert b"Invalid email or password" in response.data

def test_logout(auth_client_a):
    response = auth_client_a.get('/auth/logout', follow_redirects=True)
    assert response.status_code == 200
    assert b"You have been securely logged out" in response.data

    # Protected dashboard should now redirect to login
    dash_response = auth_client_a.get('/dashboard')
    assert dash_response.status_code == 302
    assert '/auth/login' in dash_response.headers['Location']

def test_password_change(auth_client_a, user_a):
    response = auth_client_a.post('/auth/change-password', data={
        'current_password': 'Password123!',
        'new_password': 'BrandNewPassword789',
        'confirm_new_password': 'BrandNewPassword789'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b"Your password has been securely updated" in response.data
    assert user_a.check_password('BrandNewPassword789')
