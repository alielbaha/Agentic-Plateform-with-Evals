from pydantic import BaseModel, ConfigDict, Field, StrictBool
from pgvector import Vector


from datetime import date
from pathlib import Path
from typing import Literal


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
