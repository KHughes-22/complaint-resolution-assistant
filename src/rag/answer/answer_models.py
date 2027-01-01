from pydantic import BaseModel, ConfigDict


class CitationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    document: str
    section: str
    version: str
    source_id: str


class AnswerResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    answer: str
    supported: bool
    citations: list[CitationResponse]
    limitations: list[str]