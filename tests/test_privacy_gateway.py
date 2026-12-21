import pytest 

from app.contracts import Message, PrivacyBlockedError
from app.gateway import PrivacyGateway

class FakeSanitier:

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