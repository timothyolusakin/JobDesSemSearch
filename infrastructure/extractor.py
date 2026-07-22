from __future__ import annotations
import spacy
from spacy.matcher import PhraseMatcher
from domain.taxonomies import BaseTaxonomy

class SpaCySkillExtractor:
    def __init__(self, taxonomy: BaseTaxonomy, spacy_model: str = "en_core_web_sm") -> None:
        self.taxonomy = taxonomy
        self.nlp = spacy.load(spacy_model)
        self.matcher = PhraseMatcher(self.nlp.vocab, attr="LOWER")
        self._initialize_matcher()

    def _initialize_matcher(self) -> None:
        for category, skills in self.taxonomy.get_categories().items():
            patterns = [self.nlp.make_doc(skill) for skill in skills]
            self.matcher.add(category, patterns)

    def extract_skills(self, text: str) -> dict[str, set[str]]:
        doc = self.nlp(text)
        matches = self.matcher(doc)
        extracted = {cat: set() for cat in self.taxonomy.get_categories().keys()}

        for match_id, start, end in matches:
            cat_name = self.nlp.vocab.strings[match_id]
            skill = doc[start:end].text.title()
            extracted[cat_name].add(skill)

        return extracted