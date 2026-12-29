# HireFlow Architecture

## High-Level System Overview

```mermaid
flowchart LR
    Browser["React + TypeScript SPA"] --> Nginx["Nginx Reverse Proxy"]
    Nginx --> API["FastAPI Backend (/api/v1)"]
    API --> PG["PostgreSQL"]
    API --> Redis["Redis"]
    Worker["Celery Worker"] --> Redis
    Worker --> PG
    API --> Storage["Resume Storage (Local / S3)"]
    API --> AI["Resume Parser & AI Matching Engine"]
```

## Backend Layers
- `app/core/`: configuration, structured logging, error handling, security, RBAC, rate limiting.
- `app/db/`: SQLAlchemy 2.0 base, engine, session management.
- `app/models/`: 21 normalized ORM entities with multi-tenant `organization_id` isolation.
- `app/schemas/`: Pydantic v2 request/response contracts.
- `app/services/`: business logic, storage, resume parsing, AI matching, notifications, analytics, audit logs.
- `app/api/v1/`: versioned REST endpoints.
- `app/tasks/`: Celery background tasks for parsing, matching, and reminders.

## Frontend Architecture
- React 18 + TypeScript + Vite + Tailwind CSS.
- TanStack Query for server state and caching.
- React Router v6 with role-protected routes (Public, Candidate, Recruiter, Hiring Manager, Admin).
- React Hook Form + Zod for accessible, validated forms.
- Recharts for recruitment funnel and time-to-hire analytics.

## Multi-Tenancy Model
Every tenant-scoped entity (`jobs`, `applications`, `interviews`, `internal_notes`, `audit_logs`, etc.) carries `organization_id`. Backend dependencies verify membership and role before returning or mutating any record.
