"""Organization and membership Pydantic schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

OrgRole = Literal["admin", "recruiter", "hiring_manager"]


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    description: str | None = None
    website: str | None = None
    retention_days: int = Field(default=365, ge=30, le=3650)


class OrganizationUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)
    description: str | None = None
    website: str | None = None
    retention_days: int | None = Field(default=None, ge=30, le=3650)


class OrganizationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    slug: str
    description: str | None
    website: str | None
    retention_days: int
    is_active: bool
    created_at: datetime


class InvitationCreate(BaseModel):
    email: EmailStr
    role: OrgRole = "recruiter"


class MembershipRoleUpdate(BaseModel):
    role: OrgRole


class MembershipResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    user_id: str
    role: str
    is_active: bool
    created_at: datetime
