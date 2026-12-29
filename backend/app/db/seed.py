"""Synthetic development seed script (never contains real candidate PII)."""

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models import (
    Application,
    ApplicationStatusHistory,
    CandidateProfile,
    CandidateSkill,
    Interview,
    Job,
    JobSkill,
    Organization,
    OrganizationMembership,
    Skill,
    User,
)


def _get_or_create_skill(db: Session, name: str) -> Skill:
    norm = name.strip().lower()
    existing = db.query(Skill).filter(Skill.normalized_name == norm).first()
    if existing:
        return existing
    skill = Skill(name=name.strip(), normalized_name=norm)
    db.add(skill)
    db.flush()
    return skill


def seed_database(db: Session) -> None:
    if db.query(Organization).filter(Organization.slug == "acme-labs").first():
        return

    org = Organization(
        name="Acme Labs",
        slug="acme-labs",
        description="Synthetic demo organization for HireFlow.",
        website="https://acme-labs.example",
    )
    db.add(org)
    db.flush()

    admin = User(email="admin@hireflow.demo", full_name="Demo Admin", password_hash=hash_password("DemoPass123"), role="admin", is_active=True, data_consent_at=datetime.now(timezone.utc))
    recruiter = User(email="recruiter@hireflow.demo", full_name="Demo Recruiter", password_hash=hash_password("DemoPass123"), role="recruiter", is_active=True, data_consent_at=datetime.now(timezone.utc))
    hm = User(email="manager@hireflow.demo", full_name="Demo Hiring Manager", password_hash=hash_password("DemoPass123"), role="hiring_manager", is_active=True, data_consent_at=datetime.now(timezone.utc))
    cand = User(email="candidate@hireflow.demo", full_name="Priya Demo", password_hash=hash_password("DemoPass123"), role="candidate", is_active=True, data_consent_at=datetime.now(timezone.utc))
    db.add_all([admin, recruiter, hm, cand])
    db.flush()

    db.add_all([
        OrganizationMembership(organization_id=org.id, user_id=admin.id, role="admin"),
        OrganizationMembership(organization_id=org.id, user_id=recruiter.id, role="recruiter"),
        OrganizationMembership(organization_id=org.id, user_id=hm.id, role="hiring_manager"),
    ])

    job = Job(
        organization_id=org.id,
        created_by_id=recruiter.id,
        hiring_manager_id=hm.id,
        title="Senior Full-Stack Engineer",
        slug="senior-full-stack-engineer",
        description="Build HireFlow features with FastAPI, PostgreSQL, React, TypeScript, and Docker.",
        requirements="4+ years with Python, FastAPI, PostgreSQL, React, and TypeScript.",
        category="Engineering",
        employment_type="full_time",
        experience_level="senior",
        min_years_experience=4.0,
        location="Remote",
        is_remote=True,
        salary_min=130000,
        salary_max=170000,
        status="published",
        published_at=datetime.now(timezone.utc),
    )
    db.add(job)
    db.flush()

    for sname, req in [("Python", True), ("FastAPI", True), ("PostgreSQL", True), ("React", True), ("Docker", False)]:
        sk = _get_or_create_skill(db, sname)
        db.add(JobSkill(job_id=job.id, skill_id=sk.id, is_required=req))

    profile = CandidateProfile(
        user_id=cand.id,
        headline="Senior Backend & React Engineer",
        summary="5 years building Python FastAPI APIs, PostgreSQL databases, and React TypeScript frontends.",
        location="Bengaluru, IN",
        years_experience=5.0,
    )
    db.add(profile)
    db.flush()
    for sname in ["Python", "FastAPI", "PostgreSQL", "React", "Docker"]:
        sk = _get_or_create_skill(db, sname)
        db.add(CandidateSkill(candidate_profile_id=profile.id, skill_id=sk.id))

    app_rec = Application(
        organization_id=org.id,
        job_id=job.id,
        candidate_profile_id=profile.id,
        cover_letter="Excited to help scale HireFlow!",
        status="shortlisted",
        shortlisted_at=datetime.now(timezone.utc),
    )
    db.add(app_rec)
    db.flush()
    db.add(ApplicationStatusHistory(application_id=app_rec.id, from_status=None, to_status="applied", changed_by_id=cand.id))
    db.add(ApplicationStatusHistory(application_id=app_rec.id, from_status="applied", to_status="shortlisted", changed_by_id=recruiter.id))
    db.add(
        Interview(
            organization_id=org.id,
            application_id=app_rec.id,
            title="Technical Architecture Screen",
            interview_type="technical",
            scheduled_at=datetime.now(timezone.utc) + timedelta(days=2),
            duration_minutes=60,
            meeting_link="https://meet.example/hireflow-demo",
            status="scheduled",
        )
    )
    db.commit()


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        seed_database(session)
        print("Seeded HireFlow demo database successfully.")
    finally:
        session.close()
