# FC-04 — Production Infrastructure, Reliability & Operational Readiness Report

Date: 2026-12-28 | Branch: `main` | HEAD: `ae20b747e5019e227e066a2de7958303c04d5953`  
Pre-edit backup: `scratch/backup_fc04/` (`SHA256SUMS.txt` OK; secret-bearing `.env*` excluded).  
**FC-04 Local Preparation: `COMPLETE` | Overall Production Infrastructure Acceptance: `PARTIAL` | Public Release: `NOT PRODUCTION READY`**  
*No commit, push, deployment, shared staging restart, DNS/TLS change, external provisioning, R2 access, model download, or `0046` downgrade performed.*

## 1. Confirmed Infrastructure Defects Found (Static Inspection)

1. `backend/docker-compose.production.yml:10`: stale comment referencing `qwen2.5vl:3b` (prod model remains undecided per `DEC-075`).
2. `backend/docker-compose.production.yml:104`: unpinned **`ollama/ollama:latest`** (staging pins `0.5.7`) — pin before prod launch.
3. `backend/docker-compose.production.yml:16`: **`nginx:1.25-alpine`** (staging uses `1.27-alpine`) — align before prod launch.
4. `backend/docker-compose.staging.yml:36`: `ollama` dependency uses `condition: service_started` (no healthcheck).
5. Active local `backend/.env.staging` (untouched): `FANSIVIBE_TRYON_PROVIDER='mock'`, `FANSIVIBE_TRYON_ENABLED` absent, `R2_ENDPOINT_URL` has leading whitespace (now stripped by `effective_r2_endpoint_url`).

*Verified clean:* `postgres-prod`, `ollama-prod`, and `prometheus-prod` have **no public ports** (only `reverse-proxy` publishes `80`/`443`); `db_password` uses Docker secrets outside git.

## 2. Verification Executed in FC-04

- **Observability, hardening, provider & backup pytest (`scratch/logs/fc04_observability_pytest.log`):** `test_staging_observability.py` + `test_production_hardening.py` + `test_fc03r_provider_config.py` + `test_pg_backup.py` → **`66 passed, 0 failed in 6.50s`**.
- **Seeded isolated PG16 backup & restore (`scratch/logs/fc04_backup_restore_seeded.log`):** `1` user + `2` wardrobe items + `1` saved look seeded via FastAPI → `pg_dump -Fc` **`152 ms` (`167,085 bytes`)**, `pg_restore --no-owner` **`486 ms`**, rev `0052 == 0052`, row counts `1,2,1 == 1,2,1`, **`ORPHAN_WARDROBE_FKS=0`**. Disposable container & dump removed.
- **Preserved FC-01–FC-03R evidence:** `5,726` backend (`0` fail), `29/29` historical `0041`, `2,793` Flutter (`0` fail), `4/4` live-HTTP Flutter, `qwen3-vl:4b-instruct` 8/8 semantic eval, `S6` prompt-injection behavioral PASS, `outfits/generate` `p50=16.0ms`, `assistant/chat` `p50=1,542.5ms`, `wardrobe_items` `10×50` `145.2 ok rps`.

## 3. Deliverables Created

1. [PRODUCTION_INFRASTRUCTURE_CONFIGURATION_REGISTER.md](file:///home/tony/projects/fansivibe_v1_backup/PRODUCTION_INFRASTRUCTURE_CONFIGURATION_REGISTER.md)
2. [PRODUCTION_DEPLOYMENT_AND_ROLLBACK_RUNBOOK.md](file:///home/tony/projects/fansivibe_v1_backup/PRODUCTION_DEPLOYMENT_AND_ROLLBACK_RUNBOOK.md)
3. [PRODUCTION_MONITORING_AND_INCIDENT_RESPONSE.md](file:///home/tony/projects/fansivibe_v1_backup/PRODUCTION_MONITORING_AND_INCIDENT_RESPONSE.md)
4. [PRODUCTION_BACKUP_AND_RECOVERY_ACCEPTANCE.md](file:///home/tony/projects/fansivibe_v1_backup/PRODUCTION_BACKUP_AND_RECOVERY_ACCEPTANCE.md)
5. [PRODUCTION_CAPACITY_AND_COST_MODEL.md](file:///home/tony/projects/fansivibe_v1_backup/PRODUCTION_CAPACITY_AND_COST_MODEL.md)
6. [FC_04_FOUNDER_INFRASTRUCTURE_DECISION_REGISTER.md](file:///home/tony/projects/fansivibe_v1_backup/FC_04_FOUNDER_INFRASTRUCTURE_DECISION_REGISTER.md)

## 4. FC-05 Readiness

**FC-05 INDEPENDENT WORK: READY** (not started). Remaining blockers are external/founder-controlled (`FDR-02`/`PG16`, `FDR-03` live R2, `FDR-06` prod AI model, `FDR-08` physical Android/iOS/TalkBack/VoiceOver/Xcode, `FDR-09` Windows-only tests, `FDR-10` prod infra/SLOs/budget/on-call, `FDR-11` legal/privacy).
