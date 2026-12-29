"""Centralized Role-Based Access Control (RBAC) permission matrix."""

from enum import Enum


class Permission(str, Enum):
    ORG_MANAGE = "org:manage"
    MEMBERS_MANAGE = "members:manage"
    AUDIT_READ = "audit:read"
    JOBS_CREATE = "jobs:create"
    JOBS_EDIT = "jobs:edit"
    JOBS_PUBLISH = "jobs:publish"
    JOBS_READ_INTERNAL = "jobs:read_internal"
    CANDIDATES_READ = "candidates:read"
    CANDIDATES_SHORTLIST = "candidates:shortlist"
    CANDIDATES_REJECT = "candidates:reject"
    INTERVIEWS_SCHEDULE = "interviews:schedule"
    INTERVIEWS_FEEDBACK = "interviews:feedback"
    ANALYTICS_READ = "analytics:read"
    EXPORTS_CREATE = "exports:create"
    NOTES_CREATE = "notes:create"
    APPLICATIONS_SELF = "applications:self"


ROLE_PERMISSIONS: dict[str, set[Permission]] = {
    "admin": set(Permission) - {Permission.APPLICATIONS_SELF},
    "recruiter": {
        Permission.JOBS_CREATE,
        Permission.JOBS_EDIT,
        Permission.JOBS_PUBLISH,
        Permission.JOBS_READ_INTERNAL,
        Permission.CANDIDATES_READ,
        Permission.CANDIDATES_SHORTLIST,
        Permission.CANDIDATES_REJECT,
        Permission.INTERVIEWS_SCHEDULE,
        Permission.INTERVIEWS_FEEDBACK,
        Permission.ANALYTICS_READ,
        Permission.EXPORTS_CREATE,
        Permission.NOTES_CREATE,
    },
    "hiring_manager": {
        Permission.JOBS_READ_INTERNAL,
        Permission.CANDIDATES_READ,
        Permission.INTERVIEWS_FEEDBACK,
        Permission.NOTES_CREATE,
    },
    "candidate": {
        Permission.APPLICATIONS_SELF,
    },
}


def has_permission(role: str, permission: Permission) -> bool:
    return permission in ROLE_PERMISSIONS.get(role, set())
