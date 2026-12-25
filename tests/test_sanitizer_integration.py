import pytest

from presidio_analyzer import AnalyzerEngine
from presidio_anonymizer import AnonymizerEngine

from app.contracts import Message
from app.sanitizer import PresidioSanitizer


@pytest.fixture(scope="module")
def sanitizer():
    return PresidioSanitizer(
        analyzer=AnalyzerEngine(),
        anonymizer=AnonymizerEngine(),
    )


@pytest.mark.parametrize(
    "text, pii, placeholder",
    [
        (
            "The customer name is Uncle Ben",
            "Uncle Ben",
            "<PERSON>",
        ),
        (
            "Contact unc@lang.org for information",
            "unc@lang.org",
            "<EMAIL_ADDRESS>",
        ),
        (
            "The phone number is +1 415 555 2671",
            "+1 415 555 2671",
            "<PHONE_NUMBER>",
        ),
    ],
)
def test_real_pii_detection(
    sanitizer, text, pii, placeholder
):
    messages = (Message("user", text),)

    result = sanitizer.sanitize(messages)

    assert pii not in result[0].content
    assert placeholder in result[0].content


def test_multiple_entities(sanitizer):
    messages = (
        Message(
            "system",
            "The customer name is Uncle Ben",
        ),
        Message(
            "user",
            "Email: unc@lang.org "
            "Phone: +1 415 555 2671",
        ),
    )

    result = sanitizer.sanitize(messages)

    assert isinstance(result, tuple)
    assert len(result) == len(messages)

    assert result[0].role == "system"
    assert result[1].role == "user"

    assert "Uncle Ben" not in result[0].content
    assert "unc@lang.org" not in result[1].content
    assert "+1 415 555 2671" not in result[1].content

    assert "<PERSON>" in result[0].content
    assert "<EMAIL_ADDRESS>" in result[1].content
    assert "<PHONE_NUMBER>" in result[1].content


def test_real_clean_text(sanitizer):
    messages = (
        Message(
            "user",
            "What are the KYC requirements?",
        ),
    )

    assert sanitizer.sanitize(messages) == messages


@pytest.mark.parametrize(
    "text, pii, placeholder",
    [
        (
            "Customer IBAN: GB82 WEST 1234 5698 7654 32",
            "GB82 WEST 1234 5698 7654 32",
            "<IBAN_CODE>",
        ),
        (
            "Customer IBAN: GB82WEST12345698765432",
            "GB82WEST12345698765432",
            "<IBAN_CODE>",
        ),
        (
            "Credit card: 4111 1111 1111 1111",
            "4111 1111 1111 1111",
            "<CREDIT_CARD>",
        ),
        (
            "Credit card: 4111111111111111",
            "4111111111111111",
            "<CREDIT_CARD>",
        ),
    ],
)
def test_financial_pii_detection(
    sanitizer, text, pii, placeholder
):
    messages = (Message("user", text),)

    result = sanitizer.sanitize(messages)

    assert pii not in result[0].content
    assert placeholder in result[0].content