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

    CLINICAL_DISCLAIMER = (
        "IMPORTANT SAFETY WARNING: AllerGuard provides informational screening only and "
        "NEVER constitutes medical advice, a prescription check, or clinical approval. "
        "Do NOT start, stop, or substitute medications based on these screening results. "
        "Always confirm active ingredients and cross-reactivity with a pharmacist or licensed physician."
    )

    @classmethod
    def screen(cls, raw_text: str, user_allergies: list = None, guest_targets: list[str] = None) -> dict:
        """
        Screens medication names and active ingredient formulations.
        """
        if not raw_text or not raw_text.strip():
            return {
                'risk_level': 'none_detected',
                'summary': 'No medication ingredient text provided.',
                'matches': [],
                'tokens': [],
                'disclaimer': cls.CLINICAL_DISCLAIMER
            }

        cleaned_text = IngredientNormalizer.clean_raw_text(raw_text)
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

        matched_token_set = set()

        for token in tokens:
            norm_token = IngredientNormalizer.normalize_term(token)
            if not norm_token:
                continue

            for alg in ALLERGENS_DATA.get('medication', []):
                canonical = alg['canonical_name']
                canon_lower = canonical.lower()

                matched_alias = None
                if norm_token == canon_lower or norm_token in alg['aliases']:
                    matched_alias = norm_token
                else:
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

                        severity = 'danger' if is_user_trigger else 'warning'
                        explanation = (
                            f"Identified pharmaceutical compound '{token}' belonging to class: {canonical}. "
                            f"{alg.get('description', '')}"
                        )
                        if is_user_trigger:
                            explanation = f"🚨 [DOCUMENTED DRUG ALLERGY] Flagged in your medication profile! {explanation}"

                        matches.append({
                            'matched_term': token,
                            'matched_allergen_name': canonical,
                            'category': 'medication',
                            'match_type': 'direct_ingredient' if matched_alias == canon_lower else 'alias',
                            'is_user_trigger': is_user_trigger,
                            'severity': severity,
                            'explanation': explanation
                        })

        # Check custom medication triggers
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
                            'category': 'medication',
                            'match_type': 'direct_ingredient',
                            'is_user_trigger': True,
                            'severity': 'danger',
                            'explanation': f"🚨 [DOCUMENTED DRUG ALLERGY] Matches your personal drug allergy: '{u_name}'."
                        })

        has_user_trigger = any(m['is_user_trigger'] for m in matches)
        has_danger = any(m['severity'] == 'danger' for m in matches)
        has_warning = len(matches) > 0

        if has_user_trigger or has_danger:
            risk_level = 'high_risk'
            summary = f"Identified {len(matches)} drug ingredient indicators requiring immediate clinical caution."
        elif has_warning:
            risk_level = 'warning'
            summary = f"Identified {len(matches)} medication compound matches."
        else:
            risk_level = 'none_detected'
            summary = f"Screened {len(tokens)} terms. No monitored high-risk drug allergen classes detected."

        return {
            'risk_level': risk_level,
            'summary': summary,
            'matches': matches,
            'tokens': tokens,
            'disclaimer': cls.CLINICAL_DISCLAIMER
        }
