from __future__ import annotations
import re
import spacy


class TextChunker:
    """Utility to break document text (CV / JD) into clean, semantic sentence/bullet chunks."""

    BULLET_PATTERN = re.compile(r'^[\s\t\u2022\u2023\u25e6\u2043\u2219\*\-\d+\.]+\s*')

    def __init__(self, spacy_model: str = "en_core_web_sm") -> None:
        try:
            self.nlp = spacy.load(spacy_model)
        except Exception:
            self.nlp = None

    def chunk_text(self, text: str) -> list[str]:
        """Split text into distinct bullet points or complete sentences."""
        if not text or not text.strip():
            return []

        chunks: list[str] = []
        # Split by newlines first
        raw_lines = re.split(r'[\r\n]+', text)

        for line in raw_lines:
            # Strip bullet prefixes from start of line cleanly
            cleaned = self.BULLET_PATTERN.sub('', line).strip()
            if not cleaned:
                continue

            # Remove multiple spaces/tabs within sentence
            cleaned = re.sub(r'\s+', ' ', cleaned)

            # If line is long (> 20 words) and spaCy is available, segment into sentences
            if len(cleaned.split()) > 20 and self.nlp:
                doc = self.nlp(cleaned)
                for sent in doc.sents:
                    sent_str = sent.text.strip()
                    if len(sent_str.split()) >= 3:
                        chunks.append(sent_str)
            else:
                if len(cleaned.split()) >= 3:
                    chunks.append(cleaned)

        return chunks if chunks else [text.strip()]
