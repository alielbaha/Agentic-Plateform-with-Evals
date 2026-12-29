import pytest 

from app.contracts import Message, PrivacyBlockedError
from app.gateway import PrivacyGateway

class FakeSanitizer:

    def sanitize(self, messages):
        return tuple(Message(role=message.role, content=message.content.replace("john@example.com", "<EMAIL_ADDRESS>")) for message in messages)


class FakeValidator:

    def validate(self, messages):
        return all("john@example.com" not in message.content for message in messages)

class SpyProvider:

    def __init__(self):
        self.calls = []

    def invoke(self, messages):
        self.calls.append(messages)
        return "safe compliance answer"


def test_sanitized_prompt_reaches_provider():
    provider = SpyProvider()

    gateway = PrivacyGateway(
        sanitizer=FakeSanitizer(),
        validator=FakeValidator(),
        provider=provider,
    )

    result = gateway.invoke((Message(role="user",content="Can I contact john@example.com?"),))

    assert result == "safe compliance answer"
    assert len(provider.calls) == 1

    outbound = provider.calls[0]

    assert "john@example.com" not in outbound[0].content
    assert "<EMAIL_ADDRESS>" in outbound[0].content


#---

class BrokenSanitizer:

    def sanitize(self,messages):
        return messages

def test_residual_pii_blocks_provider():

    provider = SpyProvider()

    gateway = PrivacyGateway(
        sanitizer = BrokenSanitizer(),
        validator= FakeValidator(),
        provider= provider,
    )


    with pytest.raises(PrivacyBlockedError):
        gateway.invoke((Message(role="user",content="contact john@example.com"),))
    assert len(provider.calls) == 0

#---
class CrashingSanitizer:
    def sanitize(self, messages):
        raise RuntimeError("sanitizer unavailable")

def test_sanitizer_failure_is_fail_closed():

    provider = SpyProvider()

    gateway = PrivacyGateway(
        sanitizer = CrashingSanitizer(),
        validator = FakeValidator(),
        provider= SpyProvider(),
    )
    
    with pytest.raises(PrivacyBlockedError):
        gateway.invoke((Message("user", "what is the kyc policy"),))

    assert len(provider.calls) == 0

#---
class CrashingValidator:
    def validate(self, messages):
        raise RuntimeError("validator unavailable")

def test_validator_failure_is_fail_closed():
    provider = SpyProvider()
    gateway = PrivacyGateway(
        sanitizer = FakeSanitizer(),
        validator = CrashingValidator(),
        provider = SpyProvider())

    

    with pytest.raises(PrivacyBlockedError):
        gateway.invoke((Message("user", "what is the AML policy"),))

    assert len(provider.calls) == 0



                             