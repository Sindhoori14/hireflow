# HireFlow Development Roadmap

Exact 100-PR roadmap executed sequentially against `main`:

- **Phase 1 (PR #1–#10):** Foundation — scaffold, FastAPI, React/TS/Vite, SQLAlchemy, Alembic, config, logging, error handling, test infra, docs.
- **Phase 2 (PR #11–#20):** Authentication & RBAC — registration, login, JWT, refresh rotation, password reset, profile, orgs, memberships, RBAC, security tests.
- **Phase 3 (PR #21–#30):** Job Management — CRUD, requirements, categories, publishing, public listings, search, filtering, pagination, tests.
- **Phase 4 (PR #31–#40):** Candidate Management — profiles, resume upload/validation/storage, applications, status, history, search, filtering, tests.
- **Phase 5 (PR #41–#50):** Resume Intelligence — PDF/DOCX extraction, pipeline, name/contact/skills/education/experience extraction, review UI, parser eval.
- **Phase 6 (PR #51–#60):** AI Matching Engine — skill normalization, job requirements, embeddings, semantic matching, skill/exp scoring, explainability, missing skills, ranking, eval.
- **Phase 7 (PR #61–#70):** Recruitment Pipeline — stages, shortlisting, rejection, Kanban board, interviews, assignments, feedback, scorecards, timeline, tests.
- **Phase 8 (PR #71–#80):** Notifications & Analytics — email service, app notifications, reminders, Celery/Redis, dashboard, funnel, time-to-hire, collaboration, CSV export, tests.
- **Phase 9 (PR #81–#90):** Security & Performance — immutable audit logs, upload security, rate limiting, tenant isolation hardening, privacy, deletion, query/task perf, security/load tests, review docs.
- **Phase 10 (PR #91–#100):** Production Readiness — responsive UI, accessibility, frontend tests, Playwright E2E, CI pipelines, Docker/Nginx, deployment docs, v1 release.
