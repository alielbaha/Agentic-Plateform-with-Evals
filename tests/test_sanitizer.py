from types import SimpleNamespace

import pytest

from app.contracts import Message
from app.sanitizer import PresidioSanitizer

class FakeAnalyzer:

    def analyze(self, text,language, entities):
        email = "ex@example.org"

        if email not in text:
            return []

        start = text.index(email)

        return [SimpleNamespace(entity_type = "EMAIL_ADDRESS", start=start, end= start+len(email))]

class FakeAnonymizer:

    def anonymize(self, text,analyzer_results):
        result = text.replace("ex@example.org", "<EMAIL_ADDRESS>")
        return SimpleNamespace(text=result)

class BrokenAnalyzer:
    def analyze(self, text,language, entities):
        raise RuntimeError("detection failed")

class InvalidAnalyzer:
    def analyze(self, text,language, entities):
        return None

class BrokenAnonymizer:
    def anonymize(self, text,analyzer_results):
        raise RuntimeError("Anonymization failed")


def test_sanitizes_all_messages():
    sanitizer = PresidioSanitizer(FakeAnalyzer(), FakeAnonymizer())
    messages = (Message("system", "Context : ex@example.org"),Message("user", "Check ex@example.org"))

    result = sanitizer.sanitize(messages)

    assert isinstance(result, tuple)

    assert result == (
        Message("system", "Context : <EMAIL_ADDRESS>"),
        Message("user", "Check <EMAIL_ADDRESS>"),
    )

    assert messages[0].content == "Context : ex@example.org"


def test_preserves_clean_text():
    sanitizer = PresidioSanitizer(
        FakeAnalyzer(),
        FakeAnonymizer(),
    )

    messages = (
        Message("user", "What are the KYC requirements?"),
    )

    assert sanitizer.sanitize(messages) == messages


def test_analyzer_error_propagates():
    sanitizer = PresidioSanitizer(
        BrokenAnalyzer(),
        FakeAnonymizer(),
    )

    with pytest.raises(RuntimeError):
        sanitizer.sanitize(
            (Message("user", "ex@example.org"),)
        )

