# Fansivibe Backup, Recovery & Staging Runbook (FD-P04D-01)

> **Status:** Operational blueprint prepared under `FD-P04D-01` (2026-12-26). **Policy approval does not mean live cloud infrastructure is provisioned or active.** Do not execute production commands without explicit authorization.

## 1. Approved Backup & Recovery Policy (`FD-P04D-01`)
- **RPO:** 24 hours (daily logical backup)
- **RTO:** 4 hours (restore runbook target)
- **Retention:** 30 days daily backups (`pg_backup.py prune --retention-days 30`)
- **Encryption:** At rest (isolated bucket SSE/KMS) and in transit (TLS 1.2+)
- **Restore rehearsal:** Monthly against disposable PostgreSQL 16
- **Storage isolation:** Separate backup bucket/account from primary database host

## 2. Backup Scheduling Specification (Not Activated)
- Recommended cron (host with least-privilege read-only backup role, **authorization required**):
  `0 3 * * * BACKUP_DATABASE_URL=<injected-secret> python backend/scripts/pg_backup.py backup --out-dir /var/backups/fansivibe`
- Transfer encrypted `.dump` + `.dump.sha256` over TLS to isolated bucket, then run `pg_backup.py prune --backup-dir ... --retention-days 30 --apply`.

## 3. Restore & Disaster Recovery Procedure
1. **Incident declaration:** Confirm data loss/corruption and freeze writes if required.
2. **Select backup:** Choose latest valid `.dump` within the 24h RPO window.
3. **Verify integrity:** `python backend/scripts/pg_backup.py verify <file.dump>` must print `CHECKSUM_OK`.
4. **Decrypt:** Decrypt in memory or chmod-600 temp dir using separate KMS/age key.
5. **Restore (disposable or replacement DB):**
   `pg_restore --no-owner --exit-on-error -d <target_db> <file.dump>`
6. **Schema & integrity verification:** Verify `alembic_version` equals head (`0051`), compare table/row counts, and confirm FK constraints.
7. **Health check:** Start backend against restored DB and verify `GET /health` and `GET /ready`.
8. **Escalate:** If checksum fails or RTO approaches 2 hours, escalate to founder/principal engineer and fall back to previous daily dump.

## 4. Encryption & Key Management Design
- **At rest:** Bucket-level SSE-KMS (AES-256) or client-side `age`/KMS envelope encryption; keys stored separately from backup objects.
- **In transit:** TLS 1.2+ for DB replication/dumps (`sslmode=require`) and HTTPS for object-storage uploads.
- **Access & audit:** Separate read-only backup role (`SELECT` only); bucket write-only IAM key for backup host; audit logging enabled for key use and bucket access.
- **Rotation & loss recovery:** Rotate encryption keys annually or on suspected exposure; store offline break-glass recovery reference outside Git and outside the backup bucket. *(No live keys generated here.)*

## 5. Staging Infrastructure Blueprint (Hardened Phase 04C Topology)
- **Host / Ingress:** Single hardened Linux VM; only `reverse-proxy` (Nginx) publishes ports `80`/`443` with TLS certs mounted at `./deploy/nginx/certs`.
- **Internal network (`fansivibe-staging-network`):** `api` (`8000`, `expose:` only), `postgres` (`5432`, `expose:` only, `POSTGRES_PASSWORD_FILE`), `ollama` (`11434`, `expose:` only).
- **Secrets:** `.env.staging` (chmod 600, outside Git) + `db_password` secret file (chmod 600, outside Git).
- **External dependencies (require provisioning):** Domain + TLS certs, private staging R2 bucket, GPU host for Ollama, Prometheus/alert routing, isolated backup bucket.

## 6. CI Failure Investigation & Rollback
- **CI (`.github/workflows/ci.yml`):** Inspect failed job (`backend-checks` or `flutter-checks`) in GitHub Actions; reproduce locally with the exact pytest/flutter command before patching on an isolated branch.
- **Rollback:** Roll back container image tag to prior known-good tag; for DB migrations, follow `alembic downgrade` only if lossless and approved (never downgrade `0046` per `FD-DB02`).
