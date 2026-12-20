from app.contracts import Message, Messages, Sanitizer, Validator, LLMProvider, PrivacyBlockedError

class PrivacyGateway:

    def __init__(self, sanitizer: Sanitizer, validator: Validator, provider: LLMProvider):
        self.sanitizer = sanitizer
        self.validator = validator
        self.provider = provider

    @staticmethod
    def _valid_messages(messages: Messages) -> bool:
        return (isinstance(messages,tuple) and len(messages)> 0 and all(isinstance(message, Message) and message.role in ("system", "user") and isinstance(message.content, str) for message in messages))