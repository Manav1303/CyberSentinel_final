from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.entities import OperatingMode, TargetStatus


class TargetCreate(BaseModel):
    url: str = Field(..., min_length=1, max_length=2048)
    owner_name: str = Field(default="unassigned", min_length=1, max_length=255)
    organization_name: str = Field(default="Default Organization", min_length=1, max_length=255)
    contact_email: EmailStr | None = None
    mode: OperatingMode = OperatingMode.AUTHORIZED


class TargetUpdate(BaseModel):
    owner_name: str | None = Field(default=None, min_length=1, max_length=255)
    organization_name: str | None = Field(default=None, min_length=1, max_length=255)
    contact_email: EmailStr | None = None
    status: TargetStatus | None = None


class TargetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    canonical_url: str
    hostname: str
    owner_name: str
    organization_name: str
    contact_email: str | None
    mode: OperatingMode
    status: TargetStatus
    created_at: datetime
    updated_at: datetime
