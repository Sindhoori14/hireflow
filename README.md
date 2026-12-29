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

## Documentation
- [Architecture](docs/ARCHITECTURE.md)
- [Development Roadmap](DEVELOPMENT_ROADMAP.md)
- [Contributing](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)
