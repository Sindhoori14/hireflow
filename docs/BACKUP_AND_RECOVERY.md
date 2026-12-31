# HireFlow PostgreSQL Backup & Recovery Guide

Use standard PostgreSQL tooling (`pg_dump` / `pg_restore`) and never run destructive restore commands against a live production database.

## 1. Create a Logical Backup

```bash
pg_dump \
  --format=custom \
  --no-owner \
  --no-privileges \
  --file="hireflow_$(date -u +%Y%m%dT%H%M%SZ).dump" \
  "$DATABASE_URL"
```

Store backup archives encrypted at rest with access restricted to operations personnel.

## 2. Verify a Backup Archive

```bash
pg_restore --list hireflow_YYYYMMDDTHHMMSSZ.dump | head -n 40
```

## 3. Restore to a Staging / Recovery Database

1. Create an empty target database (`hireflow_restore`).
2. Restore the archive:
   ```bash
   pg_restore --clean --if-exists --no-owner --dbname="$RESTORE_DATABASE_URL" hireflow_YYYYMMDDTHHMMSSZ.dump
   ```
3. Verify schema version and key row counts:
   ```bash
   cd backend
   DATABASE_URL="$RESTORE_DATABASE_URL" alembic current
   ```

## 4. Migration Safety Checklist

- Always take a verified backup **before** running `alembic upgrade head` in production.
- Test every new revision through `upgrade head -> downgrade -> upgrade head` on PostgreSQL 16 (enforced by `.github/workflows/postgres-integration.yml`).
- Never use `Base.metadata.create_all()` as a replacement for Alembic migrations in production.
