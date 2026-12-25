from app.contracts import Message, Messages

class PresidioSanitizer:
    ENTITIES = ("PERSON",
        "EMAIL_ADDRESS",
        "PHONE_NUMBER",
        "IBAN_CODE",
        "CREDIT_CARD",
        "CUSTOMER_ID",
        "ACCOUNT_ID",)

    def __init__(self,analyzer, anonymizer):
        self.analyzer = analyzer
        self.anonymizer = anonymizer

    def sanitize(self, messages: Messages) -> Messages:
        return tuple(Message(role= message.role , content = self._sanitize_text(message.content)) for message in messages)

    def _sanitize_text(self, text:str) -> str:
        analyzed_msg = self.analyzer.analyze(text, language="en", entities = list(self.ENTITIES))
        if not isinstance(analyzed_msg, list):
            raise ValueError("analyzer response is not valid")

        if not analyzed_msg:
            return text

        anonymized_msg = self.anonymizer.anonymize(text = text, analyzer_results = analyzed_msg)

        sanitized = anonymized_msg.text

        if not isinstance(sanitized,str) or sanitized == text: #2nd cndition to flag failed anonymization
            raise ValueError("anonymizer response not valid")    
            
        return sanitized

