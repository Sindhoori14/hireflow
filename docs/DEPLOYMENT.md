# HireFlow Production Deployment Guide

## Prerequisites
- Docker Engine & Docker Compose v2
- Strong random `SECRET_KEY` (64+ characters)
- TLS certificate / reverse proxy (e.g., Caddy, Nginx + Certbot, or cloud ingress)

## Quick Start with Docker Compose
```bash
cp .env.example .env
# Edit .env with strong SECRET_KEY and database credentials
docker compose up --build -d
docker compose exec backend alembic upgrade head
docker compose exec backend python -m app.db.seed
```

## Health Endpoints
- Liveness: `GET /api/v1/health`
- Readiness: `GET /api/v1/ready`

## Demo Credentials (Development Seed Only)
| Role | Email | Password |
|---|---|---|
| Admin | `admin@hireflow.demo` | `DemoPass123` |
| Recruiter | `recruiter@hireflow.demo` | `DemoPass123` |
| Hiring Manager | `manager@hireflow.demo` | `DemoPass123` |
| Candidate | `candidate@hireflow.demo` | `DemoPass123` |

## Security Checklist Before Go-Live
- Set `APP_ENV=production` and `DEBUG=false`.
- Rotate `SECRET_KEY` and PostgreSQL credentials.
- Configure explicit `CORS_ORIGINS` for your production domain.
- Set `EMAIL_BACKEND=smtp` with real SMTP credentials.
- Enable automated PostgreSQL backups.
