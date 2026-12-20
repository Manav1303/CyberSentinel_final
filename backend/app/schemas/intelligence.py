from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.entities import RemediationReviewState


class KnowledgeDocumentCreate(BaseModel):
    source_name: str = Field(..., min_length=1, max_length=128)
    source_version: str = Field(..., min_length=1, max_length=64)
    source_url: str | None = Field(default=None, max_length=1024)
    license_info: str = Field(..., min_length=1, max_length=255)
    title: str = Field(..., min_length=1, max_length=512)
    content: str = Field(..., min_length=1)
    tags: list[str] = Field(default_factory=list)


class KnowledgeDocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    source_name: str
    source_version: str
    source_url: str | None
    license_info: str
    retrieved_at: datetime
    title: str
    tags: list[str]
    created_at: datetime


class KnowledgeSearchResult(BaseModel):
    chunk_id: str
    document_id: str
    source_name: str
    source_version: str
    source_url: str | None
    license_info: str
    title: str
    snippet: str
    score: float
    cwe_ids: list[str]


class CorrelateRequest(BaseModel):
    target_id: str


class VulnerabilityRelationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    source_finding_id: str
    target_finding_id: str
    relation_type: str
    explanation: str
    confidence: str
    created_at: datetime


class RemediationReviewUpdate(BaseModel):
    review_state: RemediationReviewState


class RemediationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    finding_id: str
    framework: str
    recommendation: str
    proposed_patch: str | None
    references: list[dict[str, str]]
    review_state: RemediationReviewState
    risk_score: str
    risk_factors: dict[str, object]
    created_at: datetime
