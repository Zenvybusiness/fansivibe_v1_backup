# Cloudflare R2 Staging Acceptance Register (`FDR-03` / `DEC-070`)

Date: 2026-12-28 | **Live R2 Acceptance Status: `BLOCKED` (no secret values printed or accessed)**

## 1. Local Fail-Closed Contract Checks (`fc03_perf_benchmarks.log`)

| Check | Result | Detail |
|---|---|---|
| `staging_forbids_fake` | **PASS** | `create_storage_adapter()` raises `StorageConfigurationError` when `environment="staging"` and `media_storage_provider="fake"` |
| `prod_forbids_fake` | **PASS** | `Settings()` raises `ValidationError: Production requires MEDIA_STORAGE_PROVIDER to be explicitly set to 'r2'.` |
| `r2_missing_bucket` / `r2_missing_keys` | **NOTE (env-loaded)** | Local `backend/.env` exists and populated `R2_*` into `Settings()` during the inline check; isolated unit tests must pass `_env_file=None`. Zero values printed; zero network calls made. |

## 2. Live Isolated Staging Acceptance Checklist (All `BLOCKED` Pending Founder Authorization)

| Check | Status | Required Prerequisite |
|---|---|---|
| Object upload & integrity (SHA-256) | **BLOCKED** | Explicit founder authorization & isolated staging R2 bucket |
| Private bucket access (unauth GET → `403`) | **BLOCKED** | Same |
| Presigned URL upload/download & expiry | **BLOCKED** | Same |
| Cross-account ownership rejection | **BLOCKED** | Same |
| Object deletion & derived media cleanup | **BLOCKED** | Same |
| Account deletion R2 purge | **BLOCKED** | Same |
| Transient error retry/recovery | **BLOCKED** | Same |
| CORS allowlist (staging/prod origins only) | **BLOCKED** | Same |

## 3. Exact Configuration Required (Secret Manager Only)

- `MEDIA_STORAGE_PROVIDER=r2`
- `R2_ACCOUNT_ID` and/or `R2_ENDPOINT_URL` (`https://<account_id>.r2.cloudflarestorage.com` — **note:** verify no leading whitespace)
- `R2_BUCKET_NAME` (dedicated isolated staging bucket, distinct from prod)
- `R2_ACCESS_KEY_ID` & `R2_SECRET_ACCESS_KEY` (least-privilege, single-bucket scope)
- Optional defaults: `R2_REGION=auto`, `R2_CONNECT_TIMEOUT_S=5.0`, `R2_READ_TIMEOUT_S=15.0`, `R2_MAX_RETRIES=2`
