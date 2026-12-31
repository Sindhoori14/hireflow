"""Recruitment pipeline, interview, assignment, and scorecard schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

PipelineStage = Literal[
    "applied", "screening", "shortlisted", "interview", "offer", "hired", "rejected", "withdrawn"
]
InterviewType = Literal["phone", "technical", "system_design", "behavioral", "panel", "final"]
Recommendation = Literal["strong_yes", "yes", "neutral", "no", "strong_no"]


class ShortlistRequest(BaseModel):
    reason: str | None = Field(default="Shortlisted by recruiter", max_length=500)


class RejectRequest(BaseModel):
    reason: str = Field(min_length=3, max_length=500)


class InterviewCreate(BaseModel):
    application_id: str
    title: str = Field(min_length=2, max_length=255)
    interview_type: InterviewType = "technical"
    scheduled_at: datetime
    duration_minutes: int = Field(default=60, ge=15, le=240)
    meeting_link: str | None = None
    location: str | None = None
    interviewer_ids: list[str] = Field(default_factory=list)


class InterviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    application_id: str
    title: str
    interview_type: str
    scheduled_at: datetime
    duration_minutes: int
    meeting_link: str | None
    location: str | None
    status: str
    reminder_sent: bool
    created_at: datetime


class InterviewerAssignRequest(BaseModel):
    interviewer_id: str


class InterviewUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=255)
    scheduled_at: datetime | None = None
    duration_minutes: int | None = Field(default=None, ge=15, le=240)
    meeting_link: str | None = None
    location: str | None = None
    status: Literal["scheduled", "completed", "cancelled", "no_show"] | None = None


class InterviewFeedbackCreate(BaseModel):
    overall_rating: int = Field(ge=1, le=5)
    technical_score: int = Field(ge=1, le=5)
    communication_score: int = Field(ge=1, le=5)
    problem_solving_score: int = Field(ge=1, le=5)
    recommendation: Recommendation
    strengths: str | None = None
    concerns: str | None = None
    notes: str | None = None


class InterviewFeedbackResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    interview_id: str
    interviewer_id: str
    overall_rating: int
    technical_score: int
    communication_score: int
    problem_solving_score: int
    recommendation: str
    strengths: str | None
    concerns: str | None
    notes: str | None
    created_at: datetime
