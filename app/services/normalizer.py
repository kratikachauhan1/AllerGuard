"""
Text normalization, ingredient parsing, and tokenization services for AllerGuard.
"""

import re
import unicodedata

class IngredientNormalizer:
    """
    Cleans, standardizes, and segments ingredient label text into discrete tokens.
    """

    # Parenthetical introductory clauses to strip or separate
    INTRODUCTORY_PATTERNS = [
        r'^ingredients\s*:\s*',
        r'^active\s+ingredients?\s*:\s*',
        r'^inactive\s+ingredients?\s*:\s*',
        r'^other\s+ingredients?\s*:\s*',
        r'^contains\s*:\s*',
        r'^inci\s*:\s*',
        r'^composition\s*:\s*',
    ]

    # Precautionary statement introductory markers
    PRECAUTIONARY_SPLITTERS = [
        r'(\bmay contain\b[^\.\;\n]*)',
        r'(\bmanufactured in a facility that also processes\b[^\.\;\n]*)',
        r'(\bprocessed in a facility that handles\b[^\.\;\n]*)',
        r'(\bmade in a shared facility with\b[^\.\;\n]*)',
        r'(\btraces of\b[^\.\;\n]*)',
    ]

    @classmethod
    def clean_raw_text(cls, text: str) -> str:
        """Standardizes unicode characters, replaces non-breaking spaces and irregular quotes."""
        if not text:
            return ""
        # NFKD Unicode normalization
        normalized = unicodedata.normalize('NFKD', text)
        # Replace non-breaking spaces and smart quotes/dashes
        normalized = normalized.replace('\xa0', ' ')
        normalized = re.sub(r'[\u2018\u2019\u201a\u201b]', "'", normalized)
        normalized = re.sub(r'[\u201c\u201d\u201e]', '"', normalized)
        normalized = re.sub(r'[\u2013\u2014]', '-', normalized)
        # Collapse excessive whitespace
        normalized = re.sub(r'[ \t]+', ' ', normalized)
        return normalized.strip()

    @classmethod
    def extract_precautionary_statements(cls, text: str) -> tuple[str, list[str]]:
        """
        Extracts 'may contain' and shared equipment warnings, returning
        (cleaned_ingredient_text, list_of_precautionary_phrases).
        """
        precautionary_findings = []
        cleaned = text

        for pattern in cls.PRECAUTIONARY_SPLITTERS:
            matches = re.findall(pattern, cleaned, flags=re.IGNORECASE)
            for m in matches:
                phrase = m.strip()
                if phrase and phrase not in precautionary_findings:
                    precautionary_findings.append(phrase)
            # Remove from base text to prevent double matching
            cleaned = re.sub(pattern, ' ', cleaned, flags=re.IGNORECASE)

        return cleaned, precautionary_findings

    @classmethod
    def tokenize_ingredients(cls, text: str) -> list[str]:
        """
        Parses text into a clean list of individual ingredients.
        Handles commas, semicolons, bullets, and parenthetical lists.
        """
        cleaned = cls.clean_raw_text(text)

        # Strip standard introductory headers
        for intro in cls.INTRODUCTORY_PATTERNS:
            cleaned = re.sub(intro, '', cleaned, flags=re.IGNORECASE)

        # Separate precautionary statements
        main_text, _ = cls.extract_precautionary_statements(cleaned)

        # Handle nested parentheses by temporarily replacing commas inside parentheses
        buffer = []
        paren_depth = 0
        current_token = []

        for char in main_text:
            if char in '([':
                paren_depth += 1
                current_token.append(char)
            elif char in ')]':
                paren_depth = max(0, paren_depth - 1)
                current_token.append(char)
            elif (char in ',;•|\n') and (paren_depth == 0):
                token = ''.join(current_token).strip()
                if token:
                    buffer.append(token)
                current_token = []
            else:
                current_token.append(char)

        if current_token:
            token = ''.join(current_token).strip()
            if token:
                buffer.append(token)

        # Post-process tokens
        cleaned_tokens = []
        for t in buffer:
            # Strip outer punctuation, percentages, and footnotes (*, †)
            norm = re.sub(r'^[\*\†\-\•\.\s]+|[\*\†\.\s]+$', '', t)
            # Strip trailing percentage specifications like " (2%)" or " <1%"
            norm = re.sub(r'\s*\(\s*<?\d+(\.\d+)?%\s*\)', '', norm)
            if norm and len(norm) > 1:
                cleaned_tokens.append(norm)

        return cleaned_tokens

    @classmethod
    def normalize_term(cls, term: str) -> str:
        """Converts a term to lowercase, alphanumeric-focused token for matching."""
        if not term:
            return ""
        # Lowercase and remove trailing/leading non-word characters
        lowered = term.strip().lower()
        # Remove multiple spaces
        return re.sub(r'\s+', ' ', lowered)
