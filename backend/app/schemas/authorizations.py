from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.entities import AuditDecision, AuthorizationStatus


class ScopeRuleCreate(BaseModel):
    allowed_hosts: list[str] = Field(..., min_length=1)
    allowed_paths: list[str] = Field(default_factory=lambda: ["/"])
    excluded_paths: list[str] = Field(default_factory=list)
    allowed_test_types: list[str] = Field(..., min_length=1)
    max_requests_per_minute: int = Field(default=30, ge=1, le=600)
    max_concurrency: int = Field(default=2, ge=1, le=20)
    expires_at: datetime


class ScopeRuleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    authorization_id: str
    allowed_hosts: list[str]
    allowed_paths: list[str]
    excluded_paths: list[str]
    allowed_test_types: list[str]
    max_requests_per_minute: int
    max_concurrency: int
    expires_at: datetime
    created_at: datetime


class AuthorizationCreate(BaseModel):
    target_id: str
    evidence_reference: str = Field(..., min_length=1, max_length=1024)
    authority_notes: str | None = None
    verified_by: str = Field(..., min_length=1, max_length=255)
    valid_from: datetime
    expires_at: datetime
    scope_rules: list[ScopeRuleCreate] = Field(..., min_length=1)

    @model_validator(mode="after")
    def validate_dates(self) -> "AuthorizationCreate":
        if self.expires_at <= self.valid_from:
            raise ValueError("expires_at must be after valid_from.")
        return self


class AuthorizationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    target_id: str
    evidence_reference: str
    authority_notes: str | None
    verified_by: str
    status: AuthorizationStatus
    valid_from: datetime
    expires_at: datetime
    created_at: datetime
    updated_at: datetime
    scope_rules: list[ScopeRuleRead] = Field(default_factory=list)


class AuthorizationCheckRequest(BaseModel):
    target_id: str
    requested_url: str = Field(..., min_length=1, max_length=2048)
    test_type: str = Field(..., min_length=1, max_length=64)
    actor: str = Field(default="api-check", min_length=1, max_length=255)


class AuthorizationCheckResponse(BaseModel):
    allowed: bool
    reason: str
    target_id: str
    authorization_id: str | None = None
    max_requests_per_minute: int | None = None
    max_concurrency: int | None = None


class AuditLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    actor: str
    action: str
    resource_type: str
    resource_id: str
    decision: AuditDecision
    reason: str
    metadata_json: dict[str, object]
    created_at: datetime
