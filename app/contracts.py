from dataclasses import dataclass
from typing import Literal, Protocol

@dataclass(frozen=True)
class Message:
    role: Literal["system", "user"]
    content: str

Messages = tuple[Message, ...]

class Sanitizer(Protocol):
    def sanitize(self, messages: Messages) -> Messages:
        ...

class Validator(Protocol):
    def validate(self, messages: Messages) -> bool:
        ...

class LLMProvider(Protocol):
    def invoke(self, messages: Messages) -> str:
        ...

class PrivacyBlockedError(Exception):
    pass