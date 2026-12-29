# Changelog

All notable changes to HireFlow are documented in this file.

## [1.0.0] - 2026-12-29

### Added
- Complete multi-tenant recruitment platform across 10 phases and 100 distinct pull requests:
  - Phase 1: Project scaffold, FastAPI backend, React/TS/Vite frontend, SQLAlchemy 2.0 (21 models), Alembic, config, JSON logging, error handling, test infra, architecture docs.
  - Phase 2: Argon2 auth, JWT, refresh-token rotation/reuse revocation, password reset, profile, organizations, memberships/invitations, RBAC, security tests.
  - Phase 3: Job CRUD, metadata options, draft/publish/archive lifecycle, public listings, search, filtering, pagination, tests.
  - Phase 4: Candidate profiles, PDF/DOCX magic-byte validation, path-safe storage, applications, status transitions, history, search/filtering, tests.
  - Phase 5: PyMuPDF & python-docx extraction, parsing pipeline, name/contact/skill/education/experience extraction, manual review/correction API, evaluation tests.
  - Phase 6: Skill normalization, structured JD requirements, TF-IDF/optional SentenceTransformers embeddings, component scoring, fairness guardrails, explanations, ranking, Precision@K eval.
  - Phase 7: Shortlisting, rejection, Kanban pipeline board, interview scheduling, assignments, feedback, scorecards, unified timeline, tests.
  - Phase 8: Console/SMTP email service, in-app notifications, interview reminders, Celery/Redis tasks, dashboard KPIs, funnel, time-to-hire, internal notes, formula-safe CSV export, tests.
  - Phase 9: Immutable audit logs, upload hardening, rate limiting, OWASP headers, GDPR data export & deletion, seed data, pagination guards, security tests & threat model.
  - Phase 10: Responsive accessible React UI, component tests, Playwright E2E specs, Backend/Frontend/PostgreSQL-16 CI pipelines, Docker Compose + Nginx setup, deployment guide.
