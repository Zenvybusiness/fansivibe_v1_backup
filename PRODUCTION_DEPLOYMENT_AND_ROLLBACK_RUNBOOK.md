# Production Deployment & Rollback Runbook

Date: 2026-12-28 | Policy: **Forward-only database migrations (`DEC-069` / `FD-DB02`)**

## 1. Deployment Preflight Checklist

1. Verify CI/local test evidence green for release SHA & container image digest pinned (replace `ollama/ollama:latest`, align `nginx:1.27-alpine`).
2. Confirm secrets provisioned outside git (`chmod 600` secret files / secret manager): `DATABASE_URL`, `FANSIVIBE_AUTH_SECRET`, `MEDIA_UPLOAD_HMAC_SECRET`, `FANSIVIBE_OPERATOR_API_KEY`, R2 keys, `db_password` secret file.
3. Confirm `FANSIVIBE_ALLOW_DEV_TOKEN=false`, `FANSIVIBE_TRYON_ENABLED=false`, `FANSIVIBE_TRYON_PROVIDER=off`, `MEDIA_STORAGE_PROVIDER=r2`, approved prod AI model set.
4. **Take verified pre-migration `pg_dump -Fc` backup + SHA-256 checksum** before running `alembic upgrade head`.
5. Apply forward migrations only (never execute `alembic downgrade` below `0047`; `0046` guard stays intact).

## 2. Canary Rollout Sequence

1. Start/update `backend-canary` (`:8001`); wait for `/health` and `/ready` green.
2. Verify Nginx routes 5% traffic to canary with 90s timeout, 2MB payload cap, HSTS, and `X-Request-Id`.
3. Monitor error rates, p95 latency, DB pool, and AI timeout rates.
4. Promote image tag to `backend-primary` (`:8000`) once canary is stable.

## 3. Application Rollback vs Database Recovery

- **Application rollback (safe):** Revert `backend-primary`/`backend-canary` container image tag to prior `prod-stable` and reload Nginx. **Do NOT downgrade PostgreSQL schema.**
- **Database recovery (if migration fails or corrupts data):** Stop app writes, restore pre-migration `pg_dump -Fc` into a clean target database, verify `alembic_version`, row counts, and FK integrity, then cut over connection string. Follow forward-fix migrations for minor schema defects.
