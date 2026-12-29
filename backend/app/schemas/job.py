"""Job posting Pydantic schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

EmploymentType = Literal["full_time", "part_time", "contract", "internship", "temporary"]
ExperienceLevel = Literal["entry", "mid", "senior", "lead", "executive"]
JobStatus = Literal["draft", "published", "closed", "archived"]


class JobSkillInput(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    is_required: bool = True
    weight: float = Field(default=1.0, ge=0.1, le=5.0)


class JobCreate(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    description: str = Field(min_length=10)
    requirements: str = ""
    responsibilities: str = ""
    category: str = Field(default="Engineering", max_length=80)
    employment_type: EmploymentType = "full_time"
    experience_level: ExperienceLevel = "mid"
    min_years_experience: float = Field(default=0.0, ge=0.0, le=50.0)
    location: str = Field(default="Remote", max_length=255)
    is_remote: bool = True
    salary_min: int | None = Field(default=None, ge=0)
    salary_max: int | None = Field(default=None, ge=0)
    currency: str = Field(default="USD", min_length=3, max_length=8)
    hiring_manager_id: str | None = None
    skills: list[JobSkillInput] = Field(default_factory=list)


class JobUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=255)
    description: str | None = Field(default=None, min_length=10)
    requirements: str | None = None
    responsibilities: str | None = None
    category: str | None = Field(default=None, max_length=80)
    employment_type: EmploymentType | None = None
    experience_level: ExperienceLevel | None = None
    min_years_experience: float | None = Field(default=None, ge=0.0, le=50.0)
    location: str | None = Field(default=None, max_length=255)
    is_remote: bool | None = None
    salary_min: int | None = Field(default=None, ge=0)
    salary_max: int | None = Field(default=None, ge=0)
    currency: str | None = Field(default=None, min_length=3, max_length=8)
    hiring_manager_id: str | None = None
    skills: list[JobSkillInput] | None = None


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    title: str
    slug: str
    description: str
    requirements: str
    responsibilities: str
    category: str
    employment_type: str
    experience_level: str
    min_years_experience: float
    location: str
    is_remote: bool
    salary_min: int | None
    salary_max: int | None
    currency: str
    status: str
    published_at: datetime | None
    archived_at: datetime | None
    created_at: datetime
    updated_at: datetime


class JobListResponse(BaseModel):
    items: list[JobResponse]
    total: int
    page: int
    page_size: int
    pages: int
