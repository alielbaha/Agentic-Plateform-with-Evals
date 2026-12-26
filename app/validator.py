import re

from app.contracts import Message, Messages
from app.sanitizer import PresidioSanitizer

class PrivacyValidator:
    RESIDUAL_PATTERNS = (
        r"(?i)\b(?:CUST|ACCT)[-_][A-Z0-9]+\b",
        r"(?<!\d)\d(?:[ -]?\d){11,}(?!\d)",
        r"(?i)\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]){10,30}\b",
        r"(?i)\bgsk_[A-Z0-9_-]+\b",
        r"(?i)\bBearer\s+[A-Z0-9._-]+",
    )

    def __init__(self, analyzer):
        self.analyzer = analyzer

        def validate(self, messages: Messages) -> bool:
            if not isinstance(messages,tuple) or not messages:
                return False

            for message in messages:
                if not isinstance(message, Message):
                    return False

                if message.role not in ("system", "user"):
                    return False

                if not isinstance(message.content, str):
                    return False

                for pattern in self.RESIDUAL_PATTERNS:
                    if re.search(pattern, message.content):
                        return False

                results = self.analyzer.analyze(text=message.content, language="en",entities=list(PresidioSanitizer.ENTITIES))

                if not isinstance(results, list) or results:
                    return False

            return True