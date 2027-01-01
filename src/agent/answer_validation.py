"""Validate supervisor answers and citation identifiers. No model calls."""
from pydantic import BaseModel, ConfigDict, Field


class Citation(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    document: str
    section: str
    version: str
    source_id: str


class SupervisorAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    answer: str = Field(min_length=1)
    supported: bool
    citations: list[Citation]
    limitations: list[str]


def allowed_citations(evidence: list[dict]) -> list[dict]:
    citations = []
    for chunk in evidence:
        metadata = chunk.get("metadata") or {}
        values = [metadata.get(key) for key in ["title", "section_name", "version", "source_id"]]
        if all(isinstance(value, str) and value.strip() for value in values):
            citation = dict(zip(["document", "section", "version", "source_id"], values))
            if citation not in citations:
                citations.append(citation)
    return citations


def validate_answer(value, evidence, records):
    answer = SupervisorAnswer.model_validate(value)
    permitted = allowed_citations(evidence)
    for citation in answer.citations:
        if citation.model_dump() not in permitted:
            raise ValueError("The supervisor returned an unsupported citation")
    has_records = any(records.get(name) is not None for name in ["complaint", "customer", "accounts"])
    if answer.supported and not evidence and not has_records:
        raise ValueError("A supported answer needs retrieved evidence")
    if not answer.supported:
        if answer.citations or not answer.limitations:
            raise ValueError("An unsupported answer needs a limitation and no citations")
        if answer.answer != "I could not find sufficient evidence.":
            raise ValueError("The unsupported-answer wording is invalid")
    return answer.model_dump()

