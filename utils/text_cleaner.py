from __future__ import annotations
import re
import unicodedata


class TextCleaner:
    """Utility class providing tailored text normalization pipelines."""

    @staticmethod
    def normalize_whitespace(text: str) -> str:
        """Replaces multiple spaces, tabs, and newlines with a single space."""
        return re.sub(r"\s+", " ", text).strip()

    @staticmethod
    def clean_unicode(text: str) -> str:
        """Normalizes unicode characters (e.g., fancy quotes or non-breaking spaces)."""
        text = unicodedata.normalize("NFKD", text)
        return text.encode("ascii", "ignore").decode("utf-8")

    @classmethod
    def clean_for_semantic(cls, text: str) -> str:
        """Lightweight cleaning for transformer embeddings (preserves stop words)."""
        text = cls.clean_unicode(text)
        text = cls.normalize_whitespace(text)
        return text

    @classmethod
    def clean_for_extraction(cls, text: str) -> str:
        """Normalization tailored for phrase matching."""
        text = cls.clean_unicode(text)
        text = cls.normalize_whitespace(text)
        return text.lower()