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


def test_sanitizes_all_messages():
    sanitizer = PresidioSanitizer(FakeAnalyzer(), FakeAnonymizer())
    messages = (Message("system", "Context : ex@example.org"),Message("user", "Check alice@example.com"))

    result = sanitizer.sanitize(messages)

    assert isinstance(result, tuple)

    assert result == (
        Message("system", "Context: <EMAIL_ADDRESS>"),
        Message("user", "Check <EMAIL_ADDRESS>"),
    )

    assert messages[0].content == "Context: alice@example.com"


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
            (Message("user", "ex@example.com"),)
        )