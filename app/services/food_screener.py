"""
Food ingredient screening engine for AllerGuard.
Evaluates ingredient text against the canonical allergen taxonomy
and personalized user allergy profiles with strict medical safety disclaimers.
"""

import re
from app.services.normalizer import IngredientNormalizer
from app.services.knowledge_base import ALLERGENS_DATA, PRECAUTIONARY_PATTERNS

class FoodScreener:
    """
    Analyzes food ingredient text against allergen databases and user profiles.
    """

    SAFETY_MSG_MATCH = (
        "This ingredient list contains a potential match to an allergy saved in your profile. "
        "Review the ingredient information carefully and verify the product with its manufacturer before making a decision."
    )

    SAFETY_MSG_NO_SAVED_MATCH = (
        "We did not detect a match to your saved allergies in the ingredient information provided. "
        "This is NOT confirmation that the product is allergy-safe or free from allergens. "
        "Ingredient information may be incomplete, and cross-contact risks may not be listed. "
        "Verify the product label and manufacturer information."
    )

    SAFETY_MSG_GENERAL_FINDINGS = (
        "General ingredient screening completed. One or more standard food allergens were identified. "
        "To screen specifically against your personal sensitivities, create or update your allergy profile."
    )

    SAFETY_MSG_GENERAL_NO_MATCH = (
        "No standard food allergens were detected in the provided ingredient information. "
        "This is NOT confirmation that the product is allergy-safe or free from allergens. "
        "Ingredient information may be incomplete. Always inspect product packaging."
    )

    SAFETY_MSG_UNCERTAIN = (
        "The submitted ingredient information is incomplete, unreadable, or could not be parsed into valid ingredients. "
        "We cannot perform reliable allergen screening on this text. "
        "Please review the packaging photo or enter the ingredients manually."
    )

    # In-memory cached lookup structures for high-performance screening
    _LOOKUP_INITIALIZED = False
    _EXACT_MAP = {}
    _COMPILED_PATTERNS = []

    @classmethod
    def _init_lookups(cls):
        """Initializes inverted alias lookup table and pre-compiled regexes once."""
        if cls._LOOKUP_INITIALIZED:
            return

        exact_map = {}
        compiled_patterns = []

        food_allergens = ALLERGENS_DATA.get('food', [])
        for alg in food_allergens:
            canon = alg['canonical_name']
            canon_lower = canon.lower()
            exact_map[canon_lower] = (alg, canon_lower)

            for alias in alg.get('aliases', []):
                alias_lower = alias.lower().strip()
                if alias_lower:
                    exact_map[alias_lower] = (alg, alias_lower)
                    # Compile regex boundary pattern for multi-word or compound ingredients
                    pattern = re.compile(r'\b' + re.escape(alias_lower) + r'\b', re.IGNORECASE)
                    compiled_patterns.append((pattern, alg, alias_lower))

        cls._EXACT_MAP = exact_map
        cls._COMPILED_PATTERNS = compiled_patterns
        cls._LOOKUP_INITIALIZED = True

    @classmethod
    def screen(cls, raw_text: str, user_allergies: list = None, guest_targets: list[str] = None) -> dict:
        """
        Executes multi-layered, personalized screening:
        1. Validates text completeness; handles uncertain/empty input.
        2. Tokenizes ingredients and identifies precautionary cross-contact statements.
        3. Matches tokens against user-monitored allergens and canonical taxonomy.
        4. Separates personalized triggers from general non-monitored findings.
        5. Formulates responsible, non-guarantee safety messaging.
        """
        cls._init_lookups()

        if not raw_text or not raw_text.strip():
            return {
                'status_type': 'uncertain',
                'heading': 'Uncertain or Incomplete Ingredient Information',
                'risk_level': 'uncertain',
                'summary': 'No ingredient text provided for analysis.',
                'safety_message': cls.SAFETY_MSG_UNCERTAIN,
                'personalized_matches': [],
                'precautionary_statements': [],
                'other_allergens': [],
                'matches': [],
                'tokens': [],
                'has_profile': bool(user_allergies or guest_targets),
                'disclaimer': cls.SAFETY_MSG_UNCERTAIN
            }

        # Step 1: Precautionary statement extraction & tokenization
        cleaned_text, precautionary_statements = IngredientNormalizer.extract_precautionary_statements(raw_text)
        tokens = IngredientNormalizer.tokenize_ingredients(cleaned_text)

        # Handle unparseable or extremely short non-ingredient text
        if len(tokens) == 0:
            return {
                'status_type': 'uncertain',
                'heading': 'Uncertain or Incomplete Ingredient Information',
                'risk_level': 'uncertain',
                'summary': 'The input could not be segmented into recognizable ingredients.',
                'safety_message': cls.SAFETY_MSG_UNCERTAIN,
                'personalized_matches': [],
                'precautionary_statements': precautionary_statements,
                'other_allergens': [],
                'matches': [],
                'tokens': [],
                'has_profile': bool(user_allergies or guest_targets),
                'disclaimer': cls.SAFETY_MSG_UNCERTAIN
            }

        # Step 2: Build set of user's personal triggers
        user_allergen_map = {} # canonical/custom name lower -> display name
        if user_allergies:
            for ua in user_allergies:
                display = ua.display_name if hasattr(ua, 'display_name') else str(ua)
                norm_display = display.strip().lower()
                user_allergen_map[norm_display] = display
                # Also include allergen canonical name if linked to standard taxonomy
                if hasattr(ua, 'allergen') and ua.allergen:
                    user_allergen_map[ua.allergen.canonical_name.strip().lower()] = ua.allergen.canonical_name

        if guest_targets:
            for gt in guest_targets:
                if gt and gt.strip():
                    cleaned_gt = gt.strip().lower()
                    user_allergen_map[cleaned_gt] = gt.strip().title()

        has_profile = len(user_allergen_map) > 0

        # Step 3: Match tokens against taxonomy using high-speed cached lookup
        all_matches = []
        matched_token_keys = set()

        for token in tokens:
            norm_token = IngredientNormalizer.normalize_term(token)
            if not norm_token:
                continue

            # A. Direct exact alias match (O(1))
            alg = None
            matched_alias = None
            if norm_token in cls._EXACT_MAP:
                alg, matched_alias = cls._EXACT_MAP[norm_token]
            else:
                # B. Substring word-boundary match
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

                    # Determine if this allergen is in user's personal profile
                    is_user_trigger = False
                    saved_allergy_name = None

                    # Check direct or alias match against user allergens
                    for u_norm, u_disp in user_allergen_map.items():
                        if u_norm == canon_lower or u_norm == matched_alias or u_norm in norm_token or canon_lower in u_norm:
                            is_user_trigger = True
                            saved_allergy_name = u_disp
                            break

                    match_type = 'direct_ingredient' if matched_alias == canon_lower else 'alias'
                    severity = 'danger' if is_user_trigger else 'warning'

                    explanation = (
                        f"Matched '{token}' to {canonical}. "
                        f"{alg.get('description', '')}"
                    )
                    if is_user_trigger:
                        explanation = f"⚠️ [PERSONAL TRIGGER] Matches your saved allergy profile for {saved_allergy_name}! {explanation}"

                    all_matches.append({
                        'matched_term': token,
                        'matched_allergen_name': canonical,
                        'category': 'food',
                        'match_type': match_type,
                        'is_user_trigger': is_user_trigger,
                        'saved_allergy_name': saved_allergy_name or canonical,
                        'severity': severity,
                        'explanation': explanation
                    })

        # Step 4: Check custom user-defined food allergens
        for u_norm, u_disp in user_allergen_map.items():
            pattern = re.compile(r'\b' + re.escape(u_norm) + r'\b', re.IGNORECASE)
            for token in tokens:
                norm_token = IngredientNormalizer.normalize_term(token)
                if pattern.search(norm_token):
                    key = (norm_token, u_disp)
                    if key not in matched_token_keys:
                        matched_token_keys.add(key)
                        all_matches.append({
                            'matched_term': token,
                            'matched_allergen_name': u_disp,
                            'category': 'food',
                            'match_type': 'direct_ingredient',
                            'is_user_trigger': True,
                            'saved_allergy_name': u_disp,
                            'severity': 'danger',
                            'explanation': f"⚠️ [PERSONAL TRIGGER] Matches your custom monitored food allergy: '{u_disp}'."
                        })

        # Step 5: Check Precautionary Statements
        for stmt in precautionary_statements:
            stmt_lower = stmt.lower()
            flagged_allergen = None
            is_user_trigger = False
            saved_allergy_name = None

            for alg in ALLERGENS_DATA.get('food', []):
                canon = alg['canonical_name']
                canon_lower = canon.lower()
                if canon_lower in stmt_lower or any(alias in stmt_lower for alias in alg.get('aliases', [])):
                    flagged_allergen = canon
                    for u_norm, u_disp in user_allergen_map.items():
                        if u_norm == canon_lower or any(alias == u_norm for alias in alg.get('aliases', [])) or u_norm in stmt_lower:
                            is_user_trigger = True
                            saved_allergy_name = u_disp
                            break
                    break

            if not flagged_allergen:
                flagged_allergen = "Cross-Contact Allergen"

            all_matches.append({
                'matched_term': stmt,
                'matched_allergen_name': flagged_allergen,
                'category': 'food',
                'match_type': 'precautionary_statement',
                'is_user_trigger': is_user_trigger,
                'saved_allergy_name': saved_allergy_name,
                'severity': 'danger' if is_user_trigger else 'warning',
                'explanation': f"Cross-contact statement on label: '{stmt}'. Facility or shared equipment exposure warning."
            })

        # Step 6: Separate matches into Personal vs Other Findings
        personal_matches = [m for m in all_matches if m['is_user_trigger']]
        other_allergens = [m for m in all_matches if not m['is_user_trigger'] and m['match_type'] != 'precautionary_statement']
        precautionary_user = [m for m in all_matches if m['is_user_trigger'] and m['match_type'] == 'precautionary_statement']

        # Step 7: Formulate Result State & Safety Messaging
        if has_profile:
            if len(personal_matches) > 0:
                status_type = 'potential_match'
                heading = 'Potential Allergen Match'
                risk_level = 'high_risk'
                summary = f"Identified {len(personal_matches)} potential match{'es' if len(personal_matches) > 1 else ''} to your saved allergy profile."
                safety_message = cls.SAFETY_MSG_MATCH
            else:
                status_type = 'no_saved_match'
                heading = 'No Saved Allergens Detected'
                risk_level = 'none_detected'
                summary = f"Screened {len(tokens)} ingredients against your saved allergy profile. No monitored triggers detected."
                safety_message = cls.SAFETY_MSG_NO_SAVED_MATCH
        else:
            # Guest or user without saved allergies
            if len(all_matches) > 0:
                status_type = 'general_findings'
                heading = 'General Ingredient Screening'
                risk_level = 'warning'
                summary = f"Detected {len(all_matches)} common food allergen indicator{'s' if len(all_matches) > 1 else ''}."
                safety_message = cls.SAFETY_MSG_GENERAL_FINDINGS
            else:
                status_type = 'general_findings'
                heading = 'General Ingredient Screening'
                risk_level = 'none_detected'
                summary = f"Screened {len(tokens)} ingredients. No standard common food allergens detected."
                safety_message = cls.SAFETY_MSG_GENERAL_NO_MATCH

        return {
            'status_type': status_type,
            'heading': heading,
            'risk_level': risk_level,
            'summary': summary,
            'safety_message': safety_message,
            'personalized_matches': personal_matches,
            'other_allergens': other_allergens,
            'precautionary_statements': precautionary_statements,
            'matches': all_matches,
            'tokens': tokens,
            'has_profile': has_profile,
            'disclaimer': safety_message
        }
