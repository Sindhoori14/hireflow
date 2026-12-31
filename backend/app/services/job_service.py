"""Reusable query builder and helpers for job filtering and sorting."""

from sqlalchemy import asc, desc, or_
from sqlalchemy.orm import Query

from app.models import Job


def _escape_like(term: str) -> str:
    """Escape SQL LIKE/ILIKE wildcard characters so user input matches literally."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def apply_job_filters(
    query: Query,
    *,
    search: str | None = None,
    category: str | None = None,
    employment_type: str | None = None,
    experience_level: str | None = None,
    location: str | None = None,
    is_remote: bool | None = None,
    min_salary: int | None = None,
    status: str | None = None,
) -> Query:
    if search and search.strip():
        term = f"%{_escape_like(search.strip())}%"
        query = query.filter(
            or_(
                Job.title.ilike(term, escape="\\"),
                Job.description.ilike(term, escape="\\"),
                Job.requirements.ilike(term, escape="\\"),
            )
        )
    if category:
        query = query.filter(Job.category == category)
    if employment_type:
        query = query.filter(Job.employment_type == employment_type)
    if experience_level:
        query = query.filter(Job.experience_level == experience_level)
    if location and location.strip():
        loc_term = f"%{_escape_like(location.strip())}%"
        query = query.filter(Job.location.ilike(loc_term, escape="\\"))
    if is_remote is not None:
        query = query.filter(Job.is_remote.is_(is_remote))
    if min_salary is not None and min_salary >= 0:
        query = query.filter(or_(Job.salary_max >= min_salary, Job.salary_min >= min_salary))
    if status:
        query = query.filter(Job.status == status)
    return query


def apply_job_sort(query: Query, sort_by: str = "created_at", sort_order: str = "desc") -> Query:
    allowed = {"created_at", "published_at", "title", "salary_max", "status"}
    col_name = sort_by if sort_by in allowed else "created_at"
    direction = sort_order.lower() if isinstance(sort_order, str) else "desc"
    col = getattr(Job, col_name)
    return query.order_by(asc(col) if direction == "asc" else desc(col))
