# HireFlow — AI-Powered Recruitment and Applicant Tracking Platform

HireFlow is a production-style, multi-tenant AI-powered recruitment and applicant tracking platform (ATS) built with FastAPI, SQLAlchemy 2.0, PostgreSQL, React, TypeScript, and an explainable NLP matching engine.

## Features
- Multi-tenant organizations with **Admin**, **Recruiter**, **Hiring Manager**, and **Candidate** roles.
- Secure JWT authentication with Argon2 password hashing and refresh-token rotation/revocation.
- Job posting lifecycle (draft, published, archived) with public search, filtering, and pagination.
- Candidate profiles, validated PDF/DOCX resume upload, and structured text parsing.
- **Explainable AI matching engine**: skill normalization, semantic similarity, required/preferred skill coverage, experience fit, missing-skill analysis, and human-in-the-loop scoring.
- Recruitment pipeline with shortlisting, rejections, Kanban board, interview scheduling, assignments, and structured scorecards.
- Background task processing (Celery + Redis), notifications, hiring analytics, and CSV export (with formula-injection protection).
- Immutable audit logging, rate limiting, data privacy consent, export, and deletion workflows.

## Technology Stack
- **Frontend:** React, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query, React Hook Form, Zod, Recharts
- **Backend:** Python, FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2, PostgreSQL
- **AI / NLP:** PyMuPDF, python-docx, scikit-learn (TF-IDF/SVD semantic fallback), optional Sentence Transformers
- **Background Jobs:** Celery, Redis
- **Testing:** Pytest, Vitest, React Testing Library, Playwright
- **Deployment:** Docker, Docker Compose, Nginx, GitHub Actions

## Local Setup
```bash
# Backend
cd backend
python -m venv .venv
.venv\Scripts\activate  # or source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Frontend
cd frontend
npm install
npm run dev
```

## Database Migrations (Alembic)
```bash
cd backend
alembic upgrade head
# Roll back automation tables revision:
alembic downgrade 0001_initial_schema
```
- `0001_initial_schema`: Core multi-tenant ATS, jobs, applications, interviews, matching, notifications, and audit tables.
- `0002_automation_tables`: Adds `automation_rules` and `automation_executions` (with unique `(rule_id, idempotency_key)` constraint and organization-scoped indexes).

## Operations, Automation & Administration
- **Recruiter Candidate Discovery (`/discovery`):** Organization-isolated ranking, filtering, pagination, side-by-side comparison (2–5 applicants), and resume extraction analysis (`GET /api/v1/jobs/{job_id}/discover-candidates`, `POST /api/v1/jobs/{job_id}/compare-candidates`, `GET /api/v1/resumes/{resume_id}/parsed`).
- **Candidate Job Recommendations (`/recommendations`):** PII-free job matching and skill-gap analysis (`GET /api/v1/candidates/me/recommendations`, `GET /api/v1/jobs/{job_id}/skill-gap`).
- **SLA Monitoring & Reporting (`/operations`):** Real timestamp-based SLA thresholds, deduplicated breach alerts, job template duplication (`POST /api/v1/jobs/{job_id}/duplicate`), and formula-injection-safe CSV exports (`applications.csv`, `interviews.csv`).
- **Workflow Automation Engine:** Allowlisted triggers/actions with idempotent execution and duplicate suppression under `/api/v1/organizations/{org_id}/automations`.
- **Organization Administration:** Member listing, invitation management (never exposing `token_hash`), revocation, deactivation/reactivation, self-privilege-elevation guards, and filterable immutable audit history (`/api/v1/organizations/{org_id}/audit-logs`).

## Testing Commands
```bash
# Backend
cd backend
pytest --cov=app --cov-report=term-missing:skip-covered -q

# Frontend
cd frontend
npm run lint
npx vitest run
npm run build
```

## Production Deployment & Operations
- **Production Docker Compose:** `docker compose -f docker-compose.prod.yml up -d --build` (requires `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `SECRET_KEY`, and `CORS_ORIGINS`; enforces health checks and non-exposed DB/Redis ports).
- **Backup & Recovery:** See [Backup and Recovery](docs/BACKUP_AND_RECOVERY.md) for `pg_dump`/`pg_restore` and migration-safety procedures.
- **CI/CD Verification:** GitHub Actions validates Backend tests + live `redis:7-alpine`, PostgreSQL 16 Alembic `upgrade -> downgrade -> upgrade`, and Frontend lint + Vitest + production build on every push to `main`.

## Documentation
- [Architecture](docs/ARCHITECTURE.md)
- [Development Roadmap](DEVELOPMENT_ROADMAP.md)
- [Contributing](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)
