# HireFlow Production Deployment Checklist (Render + Vercel + Neon + Upstash)

> Never commit real credentials. Supply all secret values directly in the hosting provider's dashboard.

## 1. Neon (PostgreSQL 16)
1. Create a Neon project and copy the **pooled** or direct `postgresql://` connection string (with `?sslmode=require`).
2. Use the SQLAlchemy psycopg driver prefix in `DATABASE_URL`:
   `postgresql+psycopg://<user>:<password>@<neon-host>/<db>?sslmode=require`

## 2. Upstash (Redis)
- HireFlow uses the standard Redis TCP client (`redis.Redis.from_url`), **not** the HTTP REST API.
- Copy the **`rediss://default:<password>@<host>:6379`** URI from Upstash and set it as `REDIS_URL`.
- If Redis is temporarily unreachable, `SlidingWindowRateLimiter` falls back to in-memory limiting (unless `RATE_LIMIT_FAIL_CLOSED_AUTH=true`).

## 3. Render (FastAPI Backend)
1. Create a **Blueprint** or **Web Service** from `render.yaml` (`rootDir: backend`).
2. Set `sync: false` secrets in Render:
   - `DATABASE_URL` (Neon URI above)
   - `REDIS_URL` (Upstash `rediss://` URI above)
   - `CORS_ORIGINS` (exact Vercel origin, e.g. `https://hireflow.vercel.app`)
   - `FRONTEND_URL` (exact Vercel URL)
3. `preDeployCommand: alembic upgrade head` runs schema migrations (`0001_initial_schema` → `0002_automation_tables`).
4. Verify health check: `GET https://<render-service>.onrender.com/api/v1/health`.

## 4. Vercel (React Frontend)
1. Import `Sindhoori14/hireflow` with **Root Directory:** `frontend`.
2. Vercel detects `frontend/vercel.json` (`npm run build` → `dist`, SPA rewrite to `/index.html`).
3. Set environment variable:
   - `VITE_API_BASE_URL=https://<render-service>.onrender.com/api/v1`
4. Redeploy and update Render's `CORS_ORIGINS` / `FRONTEND_URL` if Vercel assigns a different domain.

## 5. Durable Resume Storage (S3-Compatible)
- HireFlow supports `STORAGE_BACKEND=s3` via `S3StorageBackend` (AWS S3, Cloudflare R2, MinIO) in `backend/app/services/storage.py`.
- Objects are kept **private** (no public ACLs) with safe prefix isolation and optional short-lived presigned URLs (`60s–3600s`).
- Set these variables in production when using S3-compatible storage:
  - `STORAGE_BACKEND=s3`
  - `S3_BUCKET=<private-bucket-name>`
  - `S3_REGION=us-east-1` (or `auto` for Cloudflare R2)
  - `S3_ENDPOINT_URL=` (required for R2 / MinIO; leave blank for AWS S3)
  - `S3_ACCESS_KEY_ID=` / `S3_SECRET_ACCESS_KEY=`
  - `S3_PREFIX=resumes`
- Note: `STORAGE_BACKEND=local` is for local development/testing only; Render's default filesystem is ephemeral.

### Migrating Existing Local Resumes to S3 (Idempotent)
```bash
cd backend
# Preview transfers without uploading:
python scripts/migrate_resumes_to_s3.py --dry-run
# Upload missing objects and verify existence (never deletes local files):
python scripts/migrate_resumes_to_s3.py --apply
```

## 6. Post-Deploy Smoke Checks
- `GET /api/v1/health` returns `200 OK` without exposing secret keys.
- Register, login, refresh token, and logout across Vercel → Render domains (verify `HttpOnly`, `Secure`, `SameSite=None`, and `X-CSRF-Token`).
- Create a job, apply as a candidate, run `/discovery` and `/operations`, and inspect Render/Vercel/Neon logs.
