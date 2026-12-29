# HireFlow Security Review & Threat Model

## Implemented Controls
- **Authentication:** Argon2id password hashing, short-lived JWT access tokens, SHA-256 hashed refresh tokens with rotation and reuse-family revocation.
- **Authorization & Multi-Tenancy:** Every tenant-scoped endpoint enforces `verify_org_membership(org_id, user, db)` and role permissions (`app/core/rbac.py`).
- **File Upload Security:** Extension allow-list (`.pdf`, `.docx`), MIME checks, max size limit, magic-byte validation, UUID storage names, path-traversal guards, null-byte and macro markers checks.
- **Headers & Abuse Protection:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, and per-IP sliding-window rate limiting.
- **CSV Export Safety:** Leading `=`, `+`, `-`, `@` characters neutralized against formula injection (CWE-1236).
- **Logging & Audit:** Structured JSON logs and immutable `audit_logs` table automatically redact sensitive keys (`password`, `token`, `secret`, `authorization`).
- **Data Privacy:** Consent timestamps, JSON data export (`/privacy/my-data`), and right-to-erasure anonymization + resume purge (`/privacy/my-account`).
- **AI Fairness:** Protected characteristics stripped before matching; AI scores are strictly advisory with recruiter human-in-the-loop control.

## Known Limitations / Production Checklist
- Replace in-memory rate limiter with Redis-backed distributed limiter in multi-replica deployments.
- Store `SECRET_KEY` and DB credentials in a secrets manager (never commit `.env`).
- Configure TLS termination at Nginx/Ingress and enforce `HTTPS` HSTS.
