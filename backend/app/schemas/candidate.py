"""Candidate profile, resume, and application Pydantic schemas."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class CandidateProfileUpdate(BaseModel):
    headline: str | None = Field(default=None, max_length=255)
    summary: str | None = None
    phone: str | None = Field(default=None, max_length=64)
    location: str | None = Field(default=None, max_length=255)
    years_experience: float | None = Field(default=None, ge=0.0, le=60.0)
    linkedin_url: str | None = Field(default=None, max_length=512)
    portfolio_url: str | None = Field(default=None, max_length=512)
    education: list[dict[str, Any]] | None = None
    experience: list[dict[str, Any]] | None = None
    projects: list[dict[str, Any]] | None = None
    skills: list[str] | None = None


class CandidateProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    headline: str | None
    summary: str | None
    phone: str | None
    location: str | None
    years_experience: float
    linkedin_url: str | None
    portfolio_url: str | None
    education: list[dict[str, Any]]
    experience: list[dict[str, Any]]
    projects: list[dict[str, Any]]
    created_at: datetime
    updated_at: datetime


class ResumeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    candidate_profile_id: str
    original_filename: str
    content_type: str
    file_size_bytes: int
    sha256_hash: str
    parse_status: str
    parse_error: str | None
    created_at: datetime


class ApplicationCreate(BaseModel):
    job_id: str
    resume_id: str | None = None
    cover_letter: str | None = None


class ApplicationStatusUpdate(BaseModel):
    status: str = Field(min_length=2, max_length=32)
    reason: str | None = None


class ApplicationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    job_id: str
    candidate_profile_id: str
    resume_id: str | None
    cover_letter: str | None
    status: str
    rejection_reason: str | None
    shortlisted_at: datetime | None
    hired_at: datetime | None
    created_at: datetime
    updated_at: datetime


class ApplicationHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    from_status: str | None
    to_status: str
    changed_by_id: str | None
    reason: str | None
    created_at: datetime
