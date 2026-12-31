"""Tests for escaped LIKE filtering and safe sorting in job_service."""

from app.services.job_service import _escape_like, apply_job_filters, apply_job_sort
from app.models import Job
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


def test_escape_like_escapes_wildcards_and_backslashes():
    assert _escape_like("100%_match\\test") == "100\\%\\_match\\\\test"


def test_apply_job_filters_ignores_negative_salary_and_blank_search():
    engine = create_engine("sqlite:///:memory:")
    Session = sessionmaker(bind=engine)
    session = Session()
    try:
        base_q = session.query(Job)
        filtered = apply_job_filters(base_q, search="   ", location="", min_salary=-100)
        assert filtered.whereclause is None

        escaped_q = apply_job_filters(base_q, search="50%_dev")
        sql = str(escaped_q.statement.compile(compile_kwargs={"literal_binds": True}))
        assert "50\\%\\_dev" in sql
    finally:
        session.close()


def test_apply_job_sort_defaults_invalid_order_to_desc():
    engine = create_engine("sqlite:///:memory:")
    Session = sessionmaker(bind=engine)
    session = Session()
    try:
        q_desc = apply_job_sort(session.query(Job), sort_by="title", sort_order="INVALID")
        sql_desc = str(q_desc.statement.compile())
        assert "jobs.title DESC" in sql_desc

        q_asc = apply_job_sort(session.query(Job), sort_by="title", sort_order="ASC")
        sql_asc = str(q_asc.statement.compile())
        assert "jobs.title ASC" in sql_asc
    finally:
        session.close()
