import json

import httpx
import pytest

from presidio_anonymizer import AnonymizerEngine

from app.privacy.contracts import Message, PrivacyBlockedError
from app.privacy.recognizers import create_analyzer
from app.privacy.sanitizer import PresidioSanitizer
from app.privacy.validator import PrivacyValidator
from app.privacy.provider import GroqProvider
from app.privacy.gateway import PrivacyGateway


@pytest.fixture(scope="module")
def analyzer():
    return create_analyzer()


@pytest.fixture
def create_gateway(monkeypatch, analyzer):

    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setenv("GROQ_MODEL", "test-model")
    monkeypatch.setenv("LANGSMITH_TRACING", "false")
    monkeypatch.setenv("LANGCHAIN_TRACING_V2", "false")

    providers = []

    def factory(response_text):

        requests = []

        def mock_handler(request):
            requests.append(json.loads(request.content))

            return httpx.Response(
                200,
                json={
                    "id": "test-completion",
                    "object": "chat.completion",
                    "created": 1,
                    "model": "test-model",
                    "choices": [
                        {
                            "index": 0,
                            "message": {
                                "role": "assistant",
                                "content": response_text,
                            },
                            "finish_reason": "stop",
                        }
                    ],
                    "usage": {
                        "prompt_tokens": 10,
                        "completion_tokens": 5,
                        "total_tokens": 15,
                    },
                },
            )

        sanitizer = PresidioSanitizer(
            analyzer,
            AnonymizerEngine(),
        )

        validator = PrivacyValidator(analyzer)

        provider = GroqProvider(
            validator,
            transport=httpx.MockTransport(mock_handler),
        )

        providers.append(provider)

        gateway = PrivacyGateway(
            sanitizer,
            validator,
            provider,
        )

        return gateway, requests

    yield factory

    for provider in providers:
        provider.close()


def test_actual_outbound_payload(create_gateway):

    gateway, requests = create_gateway(
        "Review the KYC policy."
    )

    result = gateway.invoke((
        Message("user", "Contact alice@example.com"),
    ))

    assert len(requests) == 1

    assert requests[0]["messages"] == [
        {
            "role": "user",
            "content": "Contact <EMAIL_ADDRESS>",
        }
    ]

    assert "alice@example.com" not in json.dumps(requests)

    assert result == "Review the KYC policy."

def test_unsafe_response_is_blocked(create_gateway):

    gateway, requests = create_gateway(
        "Contact alice@example.com"
    )

    with pytest.raises(PrivacyBlockedError):
        gateway.invoke((
            Message("user", "Explain KYC requirements."),
        ))

    assert len(requests) == 1


def test_residual_credential_blocks_request(create_gateway):

    gateway, requests = create_gateway(
        "Review the KYC policy."
    )

    with pytest.raises(PrivacyBlockedError):
        gateway.invoke((
            Message("user", "Token: gsk_TestCanaryABCXYZ"),
        ))

    assert requests == []


def test_prepare_does_not_call_provider(create_gateway):

    gateway, requests = create_gateway(
        "Review the KYC policy."
    )

    result = gateway.prepare((
        Message("user", "Contact alice@example.com"),
    ))

    assert result[0].content == "Contact <EMAIL_ADDRESS>"
    assert requests == []