"""
Cosmetic & Skincare ingredient screening engine for AllerGuard.
Evaluates INCI ingredient lists for known contact allergens, sensitizing fragrances,
and irritating preservatives.
"""

import re
from app.services.normalizer import IngredientNormalizer
from app.services.knowledge_base import ALLERGENS_DATA

class CosmeticScreener:
    """
    Screens cosmetic, skincare, and personal care formulations.
    """

    DISCLAIMER_NO_MATCH = (
        "No monitored cosmetic allergens or restricted preservatives were identified in this text. "
        "This does NOT diagnose skin health or guarantee that you will not experience contact dermatitis. "
        "For new formulations, a patch test is always advised."
    )

    DISCLAIMER_MATCH_FOUND = (
        "Informational screening only. Identified potential contact sensitizers, fragrance allergens, "
        "or preservative compounds. Does not constitute a clinical dermatological diagnosis."
    )

    @classmethod
    def screen(cls, raw_text: str, user_allergies: list = None, guest_targets: list[str] = None) -> dict:
        """
        Parses cosmetic INCI ingredient lists and checks for contact allergens.
        """
        if not raw_text or not raw_text.strip():
            return {
                'risk_level': 'none_detected',
                'summary': 'No cosmetic ingredient text provided.',
                'matches': [],
                'tokens': [],
                'disclaimer': cls.DISCLAIMER_NO_MATCH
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

            for alg in ALLERGENS_DATA.get('skin', []):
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

                        severity = 'danger' if is_user_trigger else ('warning' if alg.get('severity_default') == 'severe' else 'info')
                        explanation = f"Detected {canonical} derivative ('{matched_alias}'). {alg.get('description', '')}"

                        if is_user_trigger:
                            explanation = f"⚠️ [PERSONAL TRIGGER] Found in your skin profile! {explanation}"

                        matches.append({
                            'matched_term': token,
                            'matched_allergen_name': canonical,
                            'category': 'skin',
                            'match_type': 'alias' if matched_alias != canon_lower else 'direct_ingredient',
                            'is_user_trigger': is_user_trigger,
                            'severity': severity,
                            'explanation': explanation
                        })

        # Check custom skin triggers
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
                            'category': 'skin',
                            'match_type': 'direct_ingredient',
                            'is_user_trigger': True,
                            'severity': 'danger',
                            'explanation': f"⚠️ [PERSONAL TRIGGER] Matches your custom skin sensitivity: '{u_name}'."
                        })

        has_user_trigger = any(m['is_user_trigger'] for m in matches)
        has_danger = any(m['severity'] == 'danger' for m in matches)
        has_warning = len(matches) > 0

        if has_user_trigger or has_danger:
            risk_level = 'high_risk'
            summary = f"Flagged {len(matches)} contact allergen or sensitivity indicators."
            disclaimer = cls.DISCLAIMER_MATCH_FOUND
        elif has_warning:
            risk_level = 'warning'
            summary = f"Flagged {len(matches)} cosmetic ingredients with potential contact sensitivity."
            disclaimer = cls.DISCLAIMER_MATCH_FOUND
        else:
            risk_level = 'none_detected'
            summary = f"Analyzed {len(tokens)} cosmetic ingredients. No monitored contact allergens found."
            disclaimer = cls.DISCLAIMER_NO_MATCH

        return {
            'risk_level': risk_level,
            'summary': summary,
            'matches': matches,
            'tokens': tokens,
            'disclaimer': disclaimer
        }
