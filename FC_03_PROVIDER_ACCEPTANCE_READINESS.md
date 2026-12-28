# FC-03 — Provider & Staging Acceptance Readiness Checklist

Date: 2026-12-28 | **Do NOT execute FC-03 until founder provides isolated staging credentials & explicit approval.**  
*No secret values belong in repository files or reports.*

## 1. Cloudflare R2 Isolated Staging Checklist (`FDR-03` / `DEC-070`)

Required environment variables (exact names from `backend/app/config/settings.py:298-322` & `storage.py:545-575`):

| Variable | Environment Scope | Notes |
|---|---|---|
| `MEDIA_STORAGE_PROVIDER=r2` | staging & production | `create_storage_adapter()` forbids fake storage in staging/prod |
| `R2_ACCOUNT_ID` | staging & production | Or supply `R2_ENDPOINT_URL` explicitly |
| `R2_ENDPOINT_URL` | staging & production | `https://<account_id>.r2.cloudflarestorage.com` |
| `R2_BUCKET_NAME` | **separate** staging vs prod buckets | Private bucket only (no public read URL) |
| `R2_ACCESS_KEY_ID` | **separate** least-privilege key per env | Object read/write/delete scoped to that single bucket only |
| `R2_SECRET_ACCESS_KEY` | secret manager only | Never commit or log |
| `R2_REGION` | optional (default `auto`) | Matches `settings.py:313` |
| `R2_CONNECT_TIMEOUT_S` | optional (default `5.0`) | Matches `settings.py:316` |
| `R2_READ_TIMEOUT_S` | optional (default `15.0`) | Matches `settings.py:319` |
| `R2_MAX_RETRIES` | optional (default `2`) | Matches `settings.py:322` |

**Security & acceptance checks for FC-03:**
1. Verify private bucket (unauthenticated HTTP GET returns `403`).
2. Verify presigned upload/download roundtrip, size/MIME rejection, and owner-scoped key isolation.
3. Verify account deletion removes owned objects and derived media.
4. Verify retry/timeout handling on transient R2 errors.
5. Verify CORS rules match only the authorized staging/production web origins.

## 2. V1 VTON Disabled Guard (`FDR-04` / `DEC-071`)

Set in V1 staging & production environments:
- `FANSIVIBE_TRYON_ENABLED=false`
- `FANSIVIBE_TRYON_PROVIDER=off`

Acceptance check: confirm `/v1/tryon/health` reports `status="disabled"` and `GET /v1/tryon/capabilities` returns `enabled=false` with zero outbound provider calls.

## 3. Authentication & Social Sign-In (`FDR-05` / `DEC-072`)

- **V1 active:** Built-in email/password auth (Argon2 + JWT + session store + rate limits). Ensure production sets explicit `FANSIVIBE_ALLOW_DEV_TOKEN=false`, distinct `FANSIVIBE_AUTH_SECRET` (≥32 chars), distinct `MEDIA_UPLOAD_HMAC_SECRET` (≥32 chars), and explicit `FANSIVIBE_OPERATOR_API_KEY` (≥32 chars).
- **Deferred/optional:** Google & Apple Sign-In remain unconfigured/inactive. **Note:** App Store Guideline 4.8 requires Sign in with Apple only if a third-party social login (such as Google) is enabled.

## 4. Reasoning Model (`FDR-06` / `DEC-073`)

Founder decision required from [PRODUCTION_REASONING_MODEL_EVALUATION.md](file:///home/tony/projects/fansivibe_v1_backup/PRODUCTION_REASONING_MODEL_EVALUATION.md) before any download or hosted provider key is configured.

## 5. Separate Weather Evaluation Requirements (`FDR-07` / `DEC-074`)

Before approving any live weather provider post-V1 or for V1 enhancement, confirm:
- **Required fields:** temperature (°C), condition text, precipitation/humidity indicator, timestamp.
- **Privacy:** coarse city/lat-lon rounding only; never store precise home coordinates unnecessarily.
- **Failure handling:** keep optional `WeatherContext` fallback (zero fabricated weather) when API unavailable/rate-limited.
- **Limits & cost:** provider quota, caching TTL, and monthly cost ceiling (`FDR-10`).

## 6. Remaining Non-Provider Prerequisites

- **`FDR-01` / `FD-P04D-01`:** Encrypted daily PG16/PG18 off-site backup schedule (RPO 24h, RTO 4h, 30d retention) + monthly isolated restore verification.
- **`FDR-08`:** Physical Android & iOS QA (`J23` camera, TalkBack/VoiceOver, macOS/Xcode iOS build & signing).
- **`FDR-09`:** Confirm whether Windows local ingest broker is used in production (if yes, run 2 Windows-only tests on a Windows host).
- **`FDR-10` / `FDR-11`:** Hosting, TLS/WAF, monitoring/alerts, staging load test, budget, legal/privacy review.
