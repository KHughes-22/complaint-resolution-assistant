from pydantic import BaseModel, ConfigDict, Field

from src.domain.models import AccessLabel


class PolicySearchRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    query: str = Field(min_length=1)
    top_k: int = Field(default=3, gt=0, strict=True)


class PolicyEvidenceMetadata(BaseModel):
    model_config = ConfigDict(extra="ignore")

    source_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    section_name: str = Field(min_length=1)
    version: str = Field(min_length=1)
    access_label: AccessLabel
    status: str | None = None


class PolicyEvidence(BaseModel):
    model_config = ConfigDict(extra="ignore")

    chunk_id: str = Field(min_length=1)
    text: str = Field(min_length=1)
    score: float = Field(
        ge=-1,
        le=1,
        allow_inf_nan=False,
    )
    metadata: PolicyEvidenceMetadata