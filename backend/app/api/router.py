"""Top-level API v1 router."""

from fastapi import APIRouter

from app.api.v1 import (
    analytics,
    applications,
    audit,
    auth,
    auth_reset,
    automations,
    candidates,
    health,
    interviews,
    jobs,
    matching,
    memberships,
    notes,
    notifications,
    organizations,
    pipeline,
    privacy,
    public_jobs,
    resume_parsing,
    resumes,
    users,
)

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(auth.router)
api_router.include_router(auth_reset.router)
api_router.include_router(users.router)
api_router.include_router(organizations.router)
api_router.include_router(memberships.router)
api_router.include_router(automations.router)
api_router.include_router(jobs.router)
api_router.include_router(public_jobs.router)
api_router.include_router(candidates.router)
api_router.include_router(resumes.router)
api_router.include_router(resume_parsing.router)
api_router.include_router(applications.router)
api_router.include_router(matching.router)
api_router.include_router(pipeline.router)
api_router.include_router(interviews.router)
api_router.include_router(notifications.router)
api_router.include_router(analytics.router)
api_router.include_router(notes.router)
api_router.include_router(audit.router)
api_router.include_router(privacy.router)
