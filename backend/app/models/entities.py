import enum
import uuid
from datetime import UTC, datetime

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


class OperatingMode(str, enum.Enum):
    LAB = "lab"
    AUTHORIZED = "authorized"


class TargetStatus(str, enum.Enum):
    PASSIVE_ONLY = "passive_only"
    AUTHORIZATION_PENDING = "authorization_pending"
    AUTHORIZED = "authorized"
    EXPIRED = "expired"
    REVOKED = "revoked"


class AuthorizationStatus(str, enum.Enum):
    PENDING = "pending"
    ACTIVE = "active"
    EXPIRED = "expired"
    REVOKED = "revoked"


class AuditDecision(str, enum.Enum):
    ALLOW = "allow"
    DENY = "deny"
    INFO = "info"


def utcnow() -> datetime:
    return datetime.now(UTC)


class Target(Base):
    __tablename__ = "targets"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    canonical_url: Mapped[str] = mapped_column(String(2048), nullable=False, unique=True)
    hostname: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    owner_name: Mapped[str] = mapped_column(String(255), nullable=False)
    organization_name: Mapped[str] = mapped_column(String(255), nullable=False)
    contact_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    mode: Mapped[OperatingMode] = mapped_column(
        Enum(OperatingMode, native_enum=False, length=32),
        nullable=False,
        default=OperatingMode.AUTHORIZED,
    )
    status: Mapped[TargetStatus] = mapped_column(
        Enum(TargetStatus, native_enum=False, length=32),
        nullable=False,
        default=TargetStatus.PASSIVE_ONLY,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    authorizations: Mapped[list["Authorization"]] = relationship(
        back_populates="target", cascade="all, delete-orphan"
    )


class Authorization(Base):
    __tablename__ = "authorizations"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    target_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("targets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    evidence_reference: Mapped[str] = mapped_column(String(1024), nullable=False)
    authority_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    verified_by: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[AuthorizationStatus] = mapped_column(
        Enum(AuthorizationStatus, native_enum=False, length=32),
        nullable=False,
        default=AuthorizationStatus.ACTIVE,
    )
    valid_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    target: Mapped[Target] = relationship(back_populates="authorizations")
    scope_rules: Mapped[list["ScopeRule"]] = relationship(
        back_populates="authorization", cascade="all, delete-orphan"
    )


class ScopeRule(Base):
    __tablename__ = "scope_rules"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    authorization_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("authorizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    allowed_hosts: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    allowed_paths: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    excluded_paths: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    allowed_test_types: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    max_requests_per_minute: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    max_concurrency: Mapped[int] = mapped_column(Integer, nullable=False, default=2)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    authorization: Mapped[Authorization] = relationship(back_populates="scope_rules")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    actor: Mapped[str] = mapped_column(String(255), nullable=False)
    action: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    resource_type: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    decision: Mapped[AuditDecision] = mapped_column(
        Enum(AuditDecision, native_enum=False, length=16),
        nullable=False,
        default=AuditDecision.INFO,
    )
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
