"""
Medication active ingredient screening engine for AllerGuard.
Screens drug active ingredients against antibiotic, NSAID, and opioid allergy classes.
Includes strict, non-negotiable medical safety disclaimers.
"""

import re
from app.services.normalizer import IngredientNormalizer
from app.services.knowledge_base import ALLERGENS_DATA

class MedicationScreener:
    """
    Identifies pharmaceutical ingredients and cross-references known drug allergy profiles.
    """

    SAFETY_MSG_MATCH = (
        "This formulation contains a medication class or active ingredient matching an allergy saved in your profile. "
        "This screening NEVER constitutes medical advice. Do NOT consume or administer this drug without immediate consultation with a pharmacist or prescribing physician."
    )

    SAFETY_MSG_NO_SAVED_MATCH = (
        "We did not detect a match to your saved medication allergies in the active ingredients provided. "
        "This screening NEVER constitutes medical advice, clinical prescription verification, or medical safety guarantee. "
        "Always confirm active ingredients and drug classes with a licensed pharmacist or physician."
    )

    SAFETY_MSG_GENERAL_FINDINGS = (
        "General pharmaceutical screening completed. Recognized drug families or active compounds were identified. "
        "This screening NEVER constitutes medical advice or prescription clearance. Always verify with your physician or pharmacist. "
        "For personalized cross-referencing, create or update your allergy profile."
    )

    SAFETY_MSG_GENERAL_NO_MATCH = (
        "No standard high-alert medication allergy classes were detected in the provided text. "
        "This screening NEVER constitutes medical advice. Always confirm full prescription monographs with a licensed pharmacist or healthcare professional."
    )

    SAFETY_MSG_UNCERTAIN = (
        "The submitted medication text could not be parsed into valid pharmaceutical active ingredients. "
        "Please review the packaging or enter the active ingredient name manually."
    )

    _LOOKUP_INITIALIZED = False
    _EXACT_MAP = {}
    _COMPILED_PATTERNS = []

    @classmethod
    def _init_lookups(cls):
        """Initializes inverted alias lookup table for medication allergens."""
        if cls._LOOKUP_INITIALIZED:
            return

        exact_map = {}
        compiled_patterns = []

        med_allergens = ALLERGENS_DATA.get('medication', [])
        for alg in med_allergens:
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
        Screens medication names and active ingredient formulations.
        """
        cls._init_lookups()

        if not raw_text or not raw_text.strip():
            return {
                'status_type': 'uncertain',
                'heading': 'Uncertain or Incomplete Ingredient Information',
                'risk_level': 'uncertain',
                'summary': 'No medication ingredient text provided.',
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
                'summary': 'Could not parse text into recognizable active ingredients.',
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

                    severity = 'danger' if is_user_trigger else 'warning'
                    explanation = f"Detected active drug compound: {canonical} ('{matched_alias}'). {alg.get('description', '')}"

                    if is_user_trigger:
                        explanation = f"⚠️ [HIGH ALERT] Matches your saved medication allergy profile for {saved_allergy_name}! {explanation}"

                    all_matches.append({
                        'matched_term': token,
                        'matched_allergen_name': canonical,
                        'category': 'medication',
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
                summary = f"Identified {len(personal_matches)} potential match{'es' if len(personal_matches) > 1 else ''} to your medication allergy profile."
                safety_message = cls.SAFETY_MSG_MATCH
            else:
                status_type = 'no_saved_match'
                heading = 'No Saved Allergens Detected'
                risk_level = 'none_detected'
                summary = f"Screened {len(tokens)} active ingredients. No monitored drug triggers detected."
                safety_message = cls.SAFETY_MSG_NO_SAVED_MATCH
        else:
            if len(all_matches) > 0:
                status_type = 'general_findings'
                heading = 'General Ingredient Screening'
                risk_level = 'warning'
                summary = f"Detected {len(all_matches)} high-alert drug class compound{'s' if len(all_matches) > 1 else ''}."
                safety_message = cls.SAFETY_MSG_GENERAL_FINDINGS
            else:
                status_type = 'general_findings'
                heading = 'General Ingredient Screening'
                risk_level = 'none_detected'
                summary = f"Screened {len(tokens)} active ingredients. No standard monitored drug classes detected."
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
