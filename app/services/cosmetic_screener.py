"""
Cosmetic & Skincare ingredient screening engine for AllerGuard.
Evaluates INCI ingredient lists for known contact allergens, sensitizing fragrances,
and irritating preservatives with dermatological safety messaging.
"""

import re
from app.services.normalizer import IngredientNormalizer
from app.services.knowledge_base import ALLERGENS_DATA

class CosmeticScreener:
    """
    Screens cosmetic, skincare, and personal care formulations.
    """

    SAFETY_MSG_MATCH = (
        "This cosmetic formulation contains an ingredient matching a skin allergen or sensitivity saved in your profile. "
        "Review the ingredient information carefully before application. Consider performing a 24-hour patch test."
    )

    SAFETY_MSG_NO_SAVED_MATCH = (
        "We did not detect a match to your saved skin sensitivities or allergies in the ingredient information provided. "
        "This does not guarantee that the product will not cause skin irritation or contact dermatitis. "
        "Formulations can vary. A patch test on a small area of skin is always recommended for new products."
    )

    SAFETY_MSG_GENERAL_FINDINGS = (
        "General cosmetic ingredient screening completed. One or more common fragrance sensitizers or preservatives were identified. "
        "To screen specifically against your personal skin triggers, create or update your allergy profile."
    )

    SAFETY_MSG_GENERAL_NO_MATCH = (
        "No standard high-risk cosmetic contact allergens were detected in this formulation. "
        "This does not guarantee complete hypoallergenic safety. Always check the full product packaging."
    )

    SAFETY_MSG_UNCERTAIN = (
        "The submitted cosmetic ingredient list could not be parsed into recognizable INCI ingredients. "
        "Please review the photo or paste the ingredient list manually."
    )

    _LOOKUP_INITIALIZED = False
    _EXACT_MAP = {}
    _COMPILED_PATTERNS = []

    @classmethod
    def _init_lookups(cls):
        """Initializes inverted alias lookup table for cosmetic allergens."""
        if cls._LOOKUP_INITIALIZED:
            return

        exact_map = {}
        compiled_patterns = []

        skin_allergens = ALLERGENS_DATA.get('skin', [])
        for alg in skin_allergens:
            canon = alg['canonical_name']
            canon_lower = canon.lower()
            exact_map[canon_lower] = (alg, canon_lower)

            for alias in alg.get('aliases', []):
                alias_lower = alias.lower().strip()
                if alias_lower:
                    exact_map[alias_lower] = (alg, alias_lower)
                    pattern = re.compile(r'\b' + re.escape(alias_lower) + r'\b', re.IGNORECASE)
                    compiled_patterns.append((pattern, alg, alias_lower))

        cls._EXACT_MAP = exact_map
        cls._COMPILED_PATTERNS = compiled_patterns
        cls._LOOKUP_INITIALIZED = True

    @classmethod
    def screen(cls, raw_text: str, user_allergies: list = None, guest_targets: list[str] = None) -> dict:
        """
        Parses cosmetic INCI ingredient lists and checks for contact allergens.
        Separates skin sensitivities into personal triggers vs general findings.
        """
        cls._init_lookups()

        if not raw_text or not raw_text.strip():
            return {
                'status_type': 'uncertain',
                'heading': 'Uncertain or Incomplete Ingredient Information',
                'risk_level': 'uncertain',
                'summary': 'No cosmetic ingredient text provided.',
                'safety_message': cls.SAFETY_MSG_UNCERTAIN,
                'personalized_matches': [],
                'other_allergens': [],
                'matches': [],
                'tokens': [],
                'has_profile': bool(user_allergies or guest_targets),
                'disclaimer': cls.SAFETY_MSG_UNCERTAIN
            }

        cleaned_text = IngredientNormalizer.clean_raw_text(raw_text)
        tokens = IngredientNormalizer.tokenize_ingredients(cleaned_text)

        if len(tokens) == 0:
            return {
                'status_type': 'uncertain',
                'heading': 'Uncertain or Incomplete Ingredient Information',
                'risk_level': 'uncertain',
                'summary': 'Could not parse text into valid INCI ingredients.',
                'safety_message': cls.SAFETY_MSG_UNCERTAIN,
                'personalized_matches': [],
                'other_allergens': [],
                'matches': [],
                'tokens': [],
                'has_profile': bool(user_allergies or guest_targets),
                'disclaimer': cls.SAFETY_MSG_UNCERTAIN
            }

        user_allergen_map = {}
        if user_allergies:
            for ua in user_allergies:
                # Include allergies in skin category, or any allergen that matches
                display = ua.display_name if hasattr(ua, 'display_name') else str(ua)
                norm_display = display.strip().lower()
                user_allergen_map[norm_display] = display
                if hasattr(ua, 'allergen') and ua.allergen:
                    user_allergen_map[ua.allergen.canonical_name.strip().lower()] = ua.allergen.canonical_name

        if guest_targets:
            for gt in guest_targets:
                if gt and gt.strip():
                    user_allergen_map[gt.strip().lower()] = gt.strip().title()

        has_profile = len(user_allergen_map) > 0

        all_matches = []
        matched_token_keys = set()

        for token in tokens:
            norm_token = IngredientNormalizer.normalize_term(token)
            if not norm_token:
                continue

            alg = None
            matched_alias = None
            if norm_token in cls._EXACT_MAP:
                alg, matched_alias = cls._EXACT_MAP[norm_token]
            else:
                for pattern, candidate_alg, alias_str in cls._COMPILED_PATTERNS:
                    if pattern.search(norm_token):
                        alg = candidate_alg
                        matched_alias = alias_str
                        break

            if alg:
                canonical = alg['canonical_name']
                canon_lower = canonical.lower()
                key = (norm_token, canonical)

                if key not in matched_token_keys:
                    matched_token_keys.add(key)

                    is_user_trigger = False
                    saved_allergy_name = None

                    for u_norm, u_disp in user_allergen_map.items():
                        if u_norm == canon_lower or u_norm == matched_alias or u_norm in norm_token:
                            is_user_trigger = True
                            saved_allergy_name = u_disp
                            break

                    severity = 'danger' if is_user_trigger else ('warning' if alg.get('severity_default') == 'severe' else 'info')
                    explanation = f"Detected {canonical} derivative ('{matched_alias}'). {alg.get('description', '')}"

                    if is_user_trigger:
                        explanation = f"⚠️ Matches your skin sensitivity profile for {saved_allergy_name}! {explanation}"

                    all_matches.append({
                        'matched_term': token,
                        'matched_allergen_name': canonical,
                        'category': 'skin',
                        'match_type': 'alias' if matched_alias != canon_lower else 'direct_ingredient',
                        'is_user_trigger': is_user_trigger,
                        'saved_allergy_name': saved_allergy_name or canonical,
                        'severity': severity,
                        'explanation': explanation
                    })

        personal_matches = [m for m in all_matches if m['is_user_trigger']]
        other_allergens = [m for m in all_matches if not m['is_user_trigger']]

        if has_profile:
            if len(personal_matches) > 0:
                status_type = 'potential_match'
                heading = 'Potential Allergen Match'
                risk_level = 'high_risk'
                summary = f"Identified {len(personal_matches)} potential match{'es' if len(personal_matches) > 1 else ''} to your skin sensitivity profile."
                safety_message = cls.SAFETY_MSG_MATCH
            else:
                status_type = 'no_saved_match'
                heading = 'No Saved Allergens Detected'
                risk_level = 'none_detected'
                summary = f"Screened {len(tokens)} cosmetic ingredients. No monitored skin triggers detected."
                safety_message = cls.SAFETY_MSG_NO_SAVED_MATCH
        else:
            if len(all_matches) > 0:
                status_type = 'general_findings'
                heading = 'General Ingredient Screening'
                risk_level = 'warning'
                summary = f"Detected {len(all_matches)} common skin sensitizer{'s' if len(all_matches) > 1 else ''}."
                safety_message = cls.SAFETY_MSG_GENERAL_FINDINGS
            else:
                status_type = 'general_findings'
                heading = 'General Ingredient Screening'
                risk_level = 'none_detected'
                summary = f"Screened {len(tokens)} ingredients. No high-risk contact allergens detected."
                safety_message = cls.SAFETY_MSG_GENERAL_NO_MATCH

        return {
            'status_type': status_type,
            'heading': heading,
            'risk_level': risk_level,
            'summary': summary,
            'safety_message': safety_message,
            'personalized_matches': personal_matches,
            'other_allergens': other_allergens,
            'matches': all_matches,
            'tokens': tokens,
            'has_profile': has_profile,
            'disclaimer': safety_message
        }
