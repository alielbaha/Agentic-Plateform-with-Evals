from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer

from app.sanitizer import PresidioSanitizer

def create_analyzer() -> AnalyzerEngine:
    analyzer = AnalyzerEngine()

    customer_pattern = Pattern(
        name = "bank_customer_id",
        regex = r"\b(?i:CUST)-[0-9]{6}\b",
        score = 1.0,
    )

    customer_recognizer = PatternRecognizer(supported_entity="CUSTOMER_ID", patterns=[customer_pattern], supported_language="en")

    
    analyzer.registry.add_recognizer(customer_recognizer)
    
    account_pattern = Pattern(
        name="bank_customer_id",
        regex=r"\b(?i:ACCT)-[0-9]{6}",
        score=1.0,
    )

    account_recognizer = PatternRecognizer("ACCOUNT_ID",patterns=[account_pattern], supported_language= "en")

    analyzer.registry.add_recognizer(account_recognizer)

    supported = set(analyzer.get_supported_entities(language="en"))

    required = set(PresidioSanitizer.ENTITIES)

    if not required.issubset(supported):
        raise RuntimeError("required PII recognizer not supporteed")

    return analyzer