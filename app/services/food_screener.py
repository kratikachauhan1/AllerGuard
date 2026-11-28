"""
Food ingredient screening engine for AllerGuard.
Matches parsed ingredient tokens against the canonical allergen taxonomy
and personalized user allergy profiles.
"""

import re
from app.services.normalizer import IngredientNormalizer
from app.services.knowledge_base import ALLERGENS_DATA, PRECAUTIONARY_PATTERNS
from app.models.allergy import Allergen, AllergenAlias

class FoodScreener:
    """
    Analyzes food ingredient text against allergen databases and user profiles.
    """

    DISCLAIMER_NO_MATCH = (
        "No monitored allergens were identified in the text available for this screening. "
        "This is NOT confirmation that the product is allergy-safe. Always verify packaging "
        "and contact the manufacturer directly if you have life-threatening allergies."
    )

    DISCLAIMER_MATCH_FOUND = (
        "Informational screening only. One or more monitored allergen indicators were detected. "
        "Review the specific flagged ingredients below and check packaging details before consuming."
    )

    @classmethod
    def screen(cls, raw_text: str, user_allergies: list = None, guest_targets: list[str] = None) -> dict:
        """
        Executes multi-layered screening:
        1. Tokenizes ingredients and identifies precautionary statements.
        2. Compares tokens against user-monitored allergens.
        3. Compares tokens against canonical food allergen taxonomy.
        4. Calculates risk level and returns an explainable summary.
        """
        if not raw_text or not raw_text.strip():
            return {
                'risk_level': 'none_detected',
                'summary': 'No ingredient text provided.',
                'matches': [],
                'tokens': [],
                'precautionary_statements': [],
                'disclaimer': cls.DISCLAIMER_NO_MATCH
            }

        # Step 1: Precautionary statement extraction & tokenization
        cleaned_text, precautionary_statements = IngredientNormalizer.extract_precautionary_statements(raw_text)
        tokens = IngredientNormalizer.tokenize_ingredients(cleaned_text)

        matches = []
        user_allergen_names = set()
        if user_allergies:
            for ua in user_allergies:
                name = ua.display_name.strip().lower() if hasattr(ua, 'display_name') else str(ua).strip().lower()
                user_allergen_names.add(name)

        if guest_targets:
            for gt in guest_targets:
                if gt and gt.strip():
                    user_allergen_names.add(gt.strip().lower())

        # Step 2: Check Precautionary Statements
        for stmt in precautionary_statements:
            stmt_lower = stmt.lower()
            # Check which allergen is mentioned in the precautionary statement
            flagged_allergen = None
            for alg in ALLERGENS_DATA.get('food', []):
                canon = alg['canonical_name'].lower()
                if canon in stmt_lower or any(alias in stmt_lower for alias in alg['aliases']):
                    flagged_allergen = alg['canonical_name']
                    is_user_trigger = (canon in user_allergen_names or
                                       any(alias in user_allergen_names for alias in alg['aliases']))
                    matches.append({
                        'matched_term': stmt,
                        'matched_allergen_name': flagged_allergen,
                        'category': 'food',
                        'match_type': 'precautionary_statement',
                        'is_user_trigger': is_user_trigger,
                        'severity': 'danger' if is_user_trigger else 'warning',
                        'explanation': f"Cross-contact warning detected: '{stmt}'. Potential shared equipment or facility exposure."
                    })

        # Step 3: Match tokens against Food Allergens and Aliases
        matched_token_set = set()

        for token in tokens:
            norm_token = IngredientNormalizer.normalize_term(token)
            if not norm_token:
                continue

            for alg in ALLERGENS_DATA.get('food', []):
                canonical = alg['canonical_name']
                canon_lower = canonical.lower()

                # Check exact canonical or alias matches
                matched_alias = None
                if norm_token == canon_lower or norm_token in alg['aliases']:
                    matched_alias = norm_token
                else:
                    # Check substring word boundary matches
                    for alias in alg['aliases']:
                        pattern = r'\b' + re.escape(alias) + r'\b'
                        if re.search(pattern, norm_token):
                            matched_alias = alias
                            break

                if matched_alias:
                    key = (norm_token, canonical)
                    if key not in matched_token_set:
                        matched_token_set.add(key)
                        is_user_trigger = (canon_lower in user_allergen_names or
                                           matched_alias in user_allergen_names or
                                           any(ua in norm_token for ua in user_allergen_names))

                        match_type = 'direct_ingredient' if matched_alias == canon_lower else 'alias'
                        severity = 'danger' if (is_user_trigger or alg.get('severity_default') == 'anaphylactic') else 'warning'

                        explanation = (
                            f"Matched '{token}' to {canonical}. "
                            f"{alg.get('description', '')}"
                        )
                        if is_user_trigger:
                            explanation = f"⚠️ [PERSONAL TRIGGER] Found in your monitored profile! {explanation}"

                        matches.append({
                            'matched_term': token,
                            'matched_allergen_name': canonical,
                            'category': 'food',
                            'match_type': match_type,
                            'is_user_trigger': is_user_trigger,
                            'severity': severity,
                            'explanation': explanation
                        })

        # Step 4: Check custom user-defined food allergens
        for u_name in user_allergen_names:
            u_clean = u_name.strip().lower()
            pattern = r'\b' + re.escape(u_clean) + r'\b'
            for token in tokens:
                norm_token = IngredientNormalizer.normalize_term(token)
                if re.search(pattern, norm_token):
                    key = (norm_token, u_name)
                    if key not in matched_token_set:
                        matched_token_set.add(key)
                        matches.append({
                            'matched_term': token,
                            'matched_allergen_name': u_name.title(),
                            'category': 'food',
                            'match_type': 'direct_ingredient',
                            'is_user_trigger': True,
                            'severity': 'danger',
                            'explanation': f"⚠️ [PERSONAL TRIGGER] Matches your custom monitored food allergy: '{u_name}'."
                        })

        # Determine overall risk level
        has_user_trigger = any(m['is_user_trigger'] for m in matches)
        has_danger = any(m['severity'] == 'danger' for m in matches)
        has_warning = len(matches) > 0

        if has_user_trigger or has_danger:
            risk_level = 'high_risk'
            summary = f"Flagged {len(matches)} potential allergen indicators (including high-priority triggers)."
            disclaimer = cls.DISCLAIMER_MATCH_FOUND
        elif has_warning:
            risk_level = 'warning'
            summary = f"Flagged {len(matches)} potential allergen indicators or precautionary notices."
            disclaimer = cls.DISCLAIMER_MATCH_FOUND
        else:
            risk_level = 'none_detected'
            summary = f"Analyzed {len(tokens)} ingredients. No monitored food allergens identified."
            disclaimer = cls.DISCLAIMER_NO_MATCH

        return {
            'risk_level': risk_level,
            'summary': summary,
            'matches': matches,
            'tokens': tokens,
            'precautionary_statements': precautionary_statements,
            'disclaimer': disclaimer
        }
