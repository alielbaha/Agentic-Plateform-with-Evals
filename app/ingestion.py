class Section(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length = 200)
    text:str = Field(min_length=1, max_length = 100_000)

