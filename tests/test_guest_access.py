from app.models.user import User
from app.models.screening import Screening

def test_guest_can_access_food_screening_get(client):
    response = client.get('/screen/food')
    assert response.status_code == 200
    assert b"Food Ingredient Screening" in response.data
    # Verify no redirect to login
    assert b"Log In" in response.data

def test_guest_can_screen_ingredients_post(client):
    # Initial count of users and screenings
    initial_users = User.query.count()
    initial_screenings = Screening.query.count()

    response = client.post('/screen/food', data={
        'product_name': 'Guest Oatmeal Bar',
        'ingredient_text': 'Rolled oats, peanut butter, honey, salt.',
        'guest_targets': 'peanut'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b"Screening Results" in response.data
    assert b"Peanut" in response.data

    # Crucial Requirement: Guest screening MUST NOT silently create database records or user accounts
    assert User.query.count() == initial_users
    assert Screening.query.count() == initial_screenings

def test_guest_cannot_access_protected_pages(client):
    protected_urls = [
        '/dashboard',
        '/profile/',
        '/profile/add',
        '/history/',
        '/journal/',
        '/environmental/',
        '/auth/account'
    ]
    for url in protected_urls:
        response = client.get(url)
        # Should redirect to login
        assert response.status_code == 302
        assert '/auth/login' in response.headers['Location']
