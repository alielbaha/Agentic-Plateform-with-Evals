from dataclasses import dataclass
from typing import Literal, Protocol

@dataclass(frozen=True)
class Message:
    role: Literal["system", "user"]
    content: str

Messages = tuple[Message, ...]
