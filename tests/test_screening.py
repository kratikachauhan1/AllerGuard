from app.services.normalizer import IngredientNormalizer
from app.services.food_screener import FoodScreener
from app.services.cosmetic_screener import CosmeticScreener
from app.services.medication_screener import MedicationScreener
from app.models.allergy import AllergyCategory, Allergen, UserAllergy

def test_normalizer_tokenization():
    raw = "Ingredients: Rolled oats, sugar, canola oil, peanuts, whey protein isolate (2%), soy lecithin; salt."
    tokens = IngredientNormalizer.tokenize_ingredients(raw)
    assert "Rolled oats" in tokens
    assert "sugar" in tokens
    assert "peanuts" in tokens
    assert "whey protein isolate" in tokens
    assert "soy lecithin" in tokens

def test_normalizer_precautionary_extraction():
    raw = "Wheat flour, palm oil, salt. May contain traces of peanuts and tree nuts."
    cleaned, statements = IngredientNormalizer.extract_precautionary_statements(raw)
    assert len(statements) > 0
    assert any("traces of" in s.lower() for s in statements)
    assert "May contain" not in cleaned

def test_food_screener_direct_and_alias_matches():
    # 'arachis oil' should map to Peanut; 'sodium caseinate' should map to Cow Milk & Dairy
    text = "Whole grain flour, arachis oil, sodium caseinate, cocoa butter."
    result = FoodScreener.screen(text)

    assert result['risk_level'] in ['warning', 'high_risk']
    matched_allergens = [m['matched_allergen_name'] for m in result['matches']]
    assert 'Peanut' in matched_allergens
    assert 'Cow Milk & Dairy' in matched_allergens

def test_food_screener_precautionary_warning():
    text = "Organic brown rice, sunflower oil, sea salt. Manufactured in a facility that also processes tree nuts."
    result = FoodScreener.screen(text)

    assert result['risk_level'] in ['warning', 'high_risk']
    assert any(m['match_type'] == 'precautionary_statement' for m in result['matches'])

def test_food_screener_personalized_profile_matching(user_a):
    food_cat = AllergyCategory.query.filter_by(code='food').first()
    sesame = Allergen.query.filter_by(category_id=food_cat.id, canonical_name='Sesame').first()
    ua = UserAllergy(user_id=user_a.id, category_id=food_cat.id, allergen_id=sesame.id, severity='severe')
    from app.extensions import db
    db.session.add(ua)
    db.session.commit()

    text = "Chickpeas, tahini, garlic, lemon juice, salt."
    # tahini is an alias for Sesame
    result = FoodScreener.screen(text, user_allergies=[ua])

    assert result['risk_level'] == 'high_risk'
    sesame_matches = [m for m in result['matches'] if m['matched_allergen_name'] == 'Sesame']
    assert len(sesame_matches) > 0
    assert sesame_matches[0]['is_user_trigger'] is True
    assert "PERSONAL TRIGGER" in sesame_matches[0]['explanation']

def test_food_screener_no_monitored_matches():
    text = "Apples, water, ascorbic acid."
    result = FoodScreener.screen(text)

    assert result['risk_level'] == 'none_detected'
    assert len(result['matches']) == 0
    # Must never claim 100% safe
    assert "NOT confirmation that the product is allergy-safe" in result['disclaimer']

def test_cosmetic_screener_preservative_and_fragrance():
    text = "Aqua, Cetearyl Alcohol, Linalool, Limonene, Methylisothiazolinone."
    result = CosmeticScreener.screen(text)

    assert result['risk_level'] in ['warning', 'high_risk']
    allergens = [m['matched_allergen_name'] for m in result['matches']]
    assert 'Fragrance Mix & Perfumes' in allergens
    assert 'Isothiazolinone Preservatives' in allergens

def test_medication_screener_antibiotic():
    text = "Amoxicillin trihydrate 500mg, microcrystalline cellulose."
    result = MedicationScreener.screen(text)

    assert result['risk_level'] in ['warning', 'high_risk']
    allergens = [m['matched_allergen_name'] for m in result['matches']]
    assert 'Penicillins & Beta-Lactams' in allergens
    assert "NEVER constitutes medical advice" in result['disclaimer']
