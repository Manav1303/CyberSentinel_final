from datetime import datetime
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.entities import DisclosureStatus


class DomainObservationCreate(BaseModel):
    domain: str = Field(..., min_length=1, max_length=255)
    source_name: str = Field(..., min_length=1, max_length=128)
    registered_at: datetime | None = None
    first_seen_at: datetime | None = None
    launch_estimate: datetime | None = None
    launch_estimate_source: str | None = Field(default=None, max_length=255)
    launch_estimate_confidence: str | None = Field(default=None, max_length=32)
    technology_fingerprints: list[str] = Field(default_factory=list)
    security_policy_url: str | None = Field(default=None, max_length=1024)
    public_security_contact: str | None = Field(default=None, max_length=320)

    @field_validator("security_policy_url")
    @classmethod
    def validate_policy_url_scheme(cls, value: str | None) -> str | None:
        if value is None:
            return None
        parsed = urlparse(value.strip())
        if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
            raise ValueError("security_policy_url must be a valid http(s) URL.")
        return value.strip()


class DomainObservationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    domain: str
    source_name: str
    registered_at: datetime | None
    first_seen_at: datetime
    observed_at: datetime
    launch_estimate: datetime | None
    launch_estimate_source: str | None
    launch_estimate_confidence: str | None
    technology_fingerprints: list[str]
    security_policy_url: str | None
    public_security_contact: str | None
    created_at: datetime


class ReportCreate(BaseModel):
    target_id: str
    report_type: str = Field(default="executive", min_length=1, max_length=64)


class ReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    target_id: str
    report_type: str
    version: int
    storage_reference: str
    sha256_hash: str
    created_at: datetime


class DisclosureCreate(BaseModel):
    finding_id: str
    recipient: EmailStr
    subject: str = Field(..., min_length=1, max_length=512)
    body: str = Field(..., min_length=1)


class DisclosureApprove(BaseModel):
    approved_by: str = Field(..., min_length=1, max_length=255)


class DisclosureRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    finding_id: str
    recipient: str
    subject: str
    body: str
    status: DisclosureStatus
    approved_by: str | None
    approved_at: datetime | None
    sent_at: datetime | None
    created_at: datetime


class PostureSnapshotRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    target_id: str
    total_findings: int
    open_findings: int
    resolved_findings: int
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    captured_at: datetime
