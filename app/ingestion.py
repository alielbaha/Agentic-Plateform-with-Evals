from pydantic import BaseModel, ConfigDict, Field, StrictBool
from pgvector import Vector


from datetime import date
from pathlib import Path
from typing import Literal

from presidio_anonymizer import AnonymizerEngine

from app.contracts import Message, PrivacyBlockedError
from app.gateway import PrivacyGateway
from app.recognizers import create_analyzer
from app.sanitizer import PresidioSanitizer
from app.validator import PrivacyValidator

from app.retrieval.repository import KnowledgeRepository



class Section(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length = 200)
    text:str = Field(min_length=1, max_length = 100_000)



class PolicyDocument(BaseModel):

    model_config = ConfigDict(extra="forbid")

    document_id: str = Field(
        pattern=r"^[A-Z][A-Z0-9_]{1,63}$"
    )

    version: str = Field(pattern=r"^\d+\.\d+$")
    source: str = Field(min_length=1, max_length=500)

    domain: Literal["aml", "kyc"]
    access_level: Literal["employee", "analyst"]

    is_current: StrictBool
    effective_date: date

    sections: list[Section] = Field(min_length=1)




class LocalOnlyProvider:

    def invoke(self, messages):
        raise PrivacyBlockedError(
            "External model calls prohibited during ingestion"
        )


def create_ingestion_gateway():

    analyzer = create_analyzer()

    return PrivacyGateway(
        sanitizer=PresidioSanitizer(
            analyzer=analyzer,
            anonymizer=AnonymizerEngine(),
        ),
        validator=PrivacyValidator(analyzer),
        provider=LocalOnlyProvider(),
    )
