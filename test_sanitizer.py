from types import SimpleNamespace

import pytest

from app.contracts import Message
from app.sanitizer import PresidioSanitizer

class FakeAnalyzer:

    def analyze(self, text,language, entities):
        email = "ex@example.fr"

        if email not in text:
            return []

        start = text.index(email)

        return [SimpleNamespace(entity_type = "EMAIL_ADDRESS", start=start, end= start+len(email))]

class FakeAnonymizer:

    def anonymize(self, text,analyzer_results):
        result = text.replace("ex@example.fr", "<EMAIL_ADRESS>")
        return SimpleNamespace(text=result)

class BrokenAnalyzer:
    def analyze(self, **kwargs):
        raise RuntimeError("detection failed")

class InvalidAnalyzer:
    def analyze(self, **kwargs):
        return None

class BrokenAnonymizer:
    def anonymize(self, **kwargs):
        raise RuntimeError("Anonymization failed")

    