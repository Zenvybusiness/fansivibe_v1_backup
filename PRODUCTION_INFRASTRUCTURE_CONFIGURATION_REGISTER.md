# Production Infrastructure Configuration Register

Date: 2026-12-28 | HEAD: `ae20b747` | *No secret values included.*

## 1. Environment Dependency Map

| Env | Reverse Proxy | App Service(s) | Database | AI Runtime | Media Storage | Public Ports |
|---|---|---|---|---|---|---|
| **Dev** | None | Local Uvicorn (`:8000`) | Local PG / Docker PG | Local Ollama (`:11434`, `qwen3-vl:4b-instruct`) | Local/fake or dev R2 | `8000` (localhost) |
| **Isolated Test** | None | TestClient / ephemeral Uvicorn (`127.0.0.1:18080`) | Disposable PG16 (`127.0.0.1:55432`, restricted role) | Local Ollama or mocks | Fake/mock (`_env_file=None`) | Loopback only |
| **Staging** (`docker-compose.staging.yml`) | `nginx:1.27-alpine` | `fansivibe-staging-api` (`:8000` internal) | `postgres:16-alpine` (`:5432` internal, volume `staging_postgres_data`) | `ollama/ollama:0.5.7` (`:11434` internal, volume `staging_ollama_data`) | Cloudflare R2 (isolated staging bucket, **live access blocked**) | `80`, `443` only |
| **Production** (`docker-compose.production.yml`) | `nginx:1.25-alpine` (**align to `1.27`**) | `backend-primary` (`:8000`, 95%) + `backend-canary` (`:8001`, 5%) | `postgres:16-alpine` (`:5432` internal, volume `postgres_prod_data`) | `ollama/ollama:latest` (**pin tag**) w/ NVIDIA GPU | Cloudflare R2 (private prod bucket) | `80`, `443` only |

## 2. Pre-Startup Configuration Blockers (Staging & Production)

- **Staging (`backend/.env.staging`, untouched):** must change `FANSIVIBE_TRYON_PROVIDER` from `mock` → `off`, add `FANSIVIBE_TRYON_ENABLED=false`, strip leading space on `R2_ENDPOINT_URL`, explicitly set `FANSIVIBE_OLLAMA_MODEL=qwen3-vl:4b-instruct` & `FANSIVIBE_VISION_MODEL=qwen3-vl:4b-instruct`, and verify R2 bucket isolation (`DEC-076`).
- **Production:** explicit `FANSIVIBE_ALLOW_DEV_TOKEN=false`, `MEDIA_STORAGE_PROVIDER=r2` + prod bucket/keys, `FANSIVIBE_TRYON_ENABLED=false` + `FANSIVIBE_TRYON_PROVIDER=off` (`DEC-071`), distinct ≥32-char `FANSIVIBE_AUTH_SECRET`, `MEDIA_UPLOAD_HMAC_SECRET`, and `FANSIVIBE_OPERATOR_API_KEY`, explicit approved prod model (`DEC-075`), TLS certs in `./deploy/tls`, DNS & WAF rules.
