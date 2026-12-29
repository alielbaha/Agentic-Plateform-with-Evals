from app.contracts import Message, Messages, Sanitizer, Validator, LLMProvider, PrivacyBlockedError

class PrivacyGateway:

    MAX_MESSAGES = 10 #random initial value
    MAX_CHARS = 100_000

    def __init__(self, sanitizer: Sanitizer, validator: Validator, provider: LLMProvider):
        self.sanitizer = sanitizer
        self.validator = validator
        self.provider = provider

    def _check_messages(self, messages: Messages):
        if not isinstance(messages, tuple) or not messages:
            raise ValueError("invalid messages")
        if len(messages) > self.MAX_MESSAGES:
            raise ValueError("too many messages")

        for message in messages:
            if not isinstance(message, Message):
                raise TypeError("message not valid")
            if message.role not in ("system", "user"):
                raise ValueError("role not valid")
            if not isinstance(message.content, str):
                raise TypeError("invalid content")

        if sum(len(message.content) for message in messages) > self.MAX_CHARS:
            raise ValueError("payload too large")


    def prepare(self, messages: Messages) -> Messages:
        try:
            self._check_messages(messages)

            sanitized = self.sanitizer.sanitize(messages)

            self._check_messages(sanitized)
            if tuple(m.role for m in sanitized) != tuple(m.role for m in messages):
                raise ValueError("message structure changed")

            if self.validator.validate(sanitized) is not True:
                raise ValueError("validation rejected")

            return sanitized        
        
        except Exception as e:
            raise PrivacyBlockedError("outbound privacy validation failed") from e


    def invoke(self, messages: Messages) -> str:

        sanitized = self.prepare(messages)

        try:
            response = self.provider.invoke(sanitized)

        except Exception as e:
            raise PrivacyBlockedError("protected model call failed") from e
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
