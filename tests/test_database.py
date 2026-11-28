from app.extensions import db
from app.models.user import User, UserProfile
from app.models.allergy import AllergyCategory, Allergen, AllergenAlias, UserAllergy
from app.models.screening import Screening, ScreeningMatch
from app.models.journal import JournalEntry, EnvironmentalLog

def test_database_user_profile_relationship(app):
    user = User(name="Db Test User", email="dbtest@example.com")
    user.set_password("DatabasePass123")
    db.session.add(user)
    db.session.flush()

    profile = UserProfile(user_id=user.id, bio="Database test bio")
    db.session.add(profile)
    db.session.commit()

    queried_user = User.query.filter_by(email="dbtest@example.com").first()
    assert queried_user.profile is not None
    assert queried_user.profile.bio == "Database test bio"

def test_database_allergen_taxonomy(app):
    food_cat = AllergyCategory.query.filter_by(code='food').first()
    assert food_cat is not None

    peanut = Allergen.query.filter_by(category_id=food_cat.id, canonical_name='Peanut').first()
    assert peanut is not None
    assert peanut.scientific_name == 'Arachis hypogaea'

    # Check aliases
    aliases = [a.alias_name for a in peanut.aliases]
    assert 'peanuts' in aliases
    assert 'arachis oil' in aliases
    assert 'groundnuts' in aliases

def test_database_screening_cascade_delete(app, user_a):
    screening = Screening(
        user_id=user_a.id,
        screening_type='food',
        product_name='Peanut Snack',
        raw_input_text='Peanuts, salt',
        risk_level='high_risk'
    )
    db.session.add(screening)
    db.session.flush()

    match = ScreeningMatch(
        screening_id=screening.id,
        matched_term='Peanuts',
        matched_allergen_name='Peanut',
        category='food',
        match_type='direct_ingredient',
        severity='danger'
    )
    db.session.add(match)
    db.session.commit()

    screening_id = screening.id
    match_id = match.id

    # Verify match exists
    assert ScreeningMatch.query.get(match_id) is not None

    # Delete screening
    db.session.delete(screening)
    db.session.commit()

    # Cascade should delete match record
    assert ScreeningMatch.query.get(match_id) is None
