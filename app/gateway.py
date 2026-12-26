from app.contracts import Message, Messages, Sanitizer, Validator, LLMProvider, PrivacyBlockedError

class PrivacyGateway:

    MAX_MESSAGES = 10 #random initial value
    MAX_CHARS = 100_000

    def __init__(self, sanitizer: Sanitizer, validator: Validator, provider: LLMProvider):
        self.sanitizer = sanitizer
        self.validator = validator
        self.provider = provider

    def _check_messages(self, messages:Messages):
        if not isinstance(messages, tuple) or not messages:
            raise ValueError("invalid messages")
        if len(messages) > self.MAX_MESSAGES:
            raise ValueError("too many messages")

        for message in messages:
            if not isinstance(message, Message):
                raise ValueError("messsage not valid")

        if message.role not in ("system", "user"):
            raise ValueError("role not valid")

        if not isinstance(message.content, str):
            raise ValueError("Invalid content.")

        
        total_chars = sum(
            len(message.content) for message in messages
        )

        if total_chars > self.MAX_CHARS:
            raise ValueError("Payload too large")

        def prepare(self, messages: Messages) -> Messages:
            try:
                self._check_messages(messages)

                sanitized = self.sanitizer.sanitize(messages)

                self._check_messages(sanitized)
                if tuple(m.role for m in sanitized) != tuple(m.role for m in messages):
                    raise ValueError("Message structure changed")

                if self._validator.validate(sanitized) is not True:
                    raise ValueError("Validation rejected")

                return sanitized        
            except Exception:
                raise PrivacyBlockedError("outbound privacy validation failed") from None


    def invoke(self, messages: Messages) -> str:

        sanitized = self.prepare(messages)

        try:
            response = self.provider.invoke(sanitized)

        except Exception:
            raise PrivacyBlockedError("protected model call failed") from None
        try:
            if not isinstance(response,str) or not response.strip():
                raise ValueError("invalid model response")
            output = (Message("user",response),)

            self._check_messages(output)

            if self.validator.validate(output) is not True:
                raise ValueError("unsafe model response")
        except Exception:
            raise PrivacyBlockedError("output privacy validation failed") from None

        return response
