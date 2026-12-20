from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.entities import FindingSeverity, FindingStatus, ScanJobStatus


class ScannerInfo(BaseModel):
    name: str
    supported_test_types: list[str]
    available: bool
    default_timeout_seconds: int


class ScanJobCreate(BaseModel):
    target_id: str
    scanner_name: str = Field(..., min_length=1, max_length=64)
    test_type: str = Field(..., min_length=1, max_length=64)
    requested_url: str = Field(..., min_length=1, max_length=2048)
    profile: str = Field(default="baseline", min_length=1, max_length=64)
    timeout_seconds: int = Field(default=300, ge=5, le=1800)


class ScanJobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    target_id: str
    authorization_id: str | None
    scanner_name: str
    scanner_version: str | None
    test_type: str
    profile: str
    requested_url: str
    status: ScanJobStatus
    timeout_seconds: int
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime


class EvidenceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    scan_job_id: str
    storage_reference: str
    sha256_hash: str
    content_type: str
    byte_size: int
    captured_at: datetime


class FindingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    scan_job_id: str
    target_id: str
    evidence_id: str | None
    scanner_name: str
    rule_id: str
    title: str
    description: str
    severity: FindingSeverity
    confidence: str
    cwe_id: str | None
    cve_id: str | None
    location: str
    remediation_hint: str | None
    status: FindingStatus
    created_at: datetime
