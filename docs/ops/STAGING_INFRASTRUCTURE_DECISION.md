# Fansivibe Staging Infrastructure Decision Brief (Phase 04E — Proposal Only)

> **Status:** Proposal awaiting founder approval. No cloud resources have been purchased or provisioned. Exact vendor pricing varies by region and usage and is intentionally not fabricated.

## 1. Three Staging Options

| Option | Topology | Compute / Storage | Complexity | Primary Cost Drivers |
|---|---|---|---|---|
| **1. Lowest-cost staging** | Single CPU VM running hardened Phase 04C Compose (Nginx + FastAPI + PG16 + mock/disabled AI) | Small Linux VM, local encrypted disk + separate backup bucket | Low | VM uptime, backup bucket storage |
| **2. Recommended balanced staging** | Single hardened Linux VM (Nginx TLS + FastAPI + PG16) + managed private R2 bucket + on-demand/external Ollama host + isolated encrypted backup bucket | Mid-size VM, managed R2, burst/on-demand GPU or API for AI | Low–Medium | VM uptime, GPU/AI hours, R2 egress/ops, backup storage |
| **3. Production-oriented staging** | Separate managed PostgreSQL 16 + containerised FastAPI (primary/canary) + dedicated GPU node + private R2 + Prometheus/alerting + isolated KMS-encrypted backup bucket | Dedicated DB + app nodes + GPU node | Medium–High | Dedicated GPU node, managed DB HA, monitoring stack, cross-account backups |

## 2. Recommendation (Early-Stage Launch)
**Option 2 (Recommended balanced staging)** matches the hardened Phase 04C Compose topology (`backend/docker-compose.staging.yml`), preserves full network isolation (only Nginx publishes `80`/`443`), keeps costs predictable by running AI on-demand or disabled during non-AI tests, and validates real R2 and backup/restore behavior (`FD-P04D-01`).

## 3. Can Run Locally vs Requires External Provisioning
- **Local:** Unit/widget tests, PG16 migrations (`0051`), backup/restore rehearsals, Compose validation, mock Try-On, mock vision/reasoning.
- **External provisioning required:** Domain + TLS certs (`./deploy/nginx/certs`), `.env.staging` + chmod-600 `db_password` secret file, private staging R2 bucket, GPU/Ollama endpoint, alert routing, isolated encrypted backup bucket + KMS/age key, Android/iOS signing keys.

## 4. Security & Backup Alignment
- Aligns with **Phase 04C** (`api`, `postgres`, `ollama` internal-only on `fansivibe-staging-network`; required `POSTGRES_PASSWORD_FILE`).
- Aligns with **`FD-P04D-01`** (RPO 24h, RTO 4h, 30d retention, encryption at rest/transit, monthly restore rehearsal, isolated backup bucket). Schedules are **not** active until authorized.

## 5. Pending Founder Decisions
1. Choose Option 1, 2, or 3 and authorize hosting provider/budget.
2. Approve pushing `.github/workflows/ci.yml` Flutter `3.35.7` pin + Phase 04E files to `main`.
3. Provision domain/TLS, staging R2 bucket, isolated backup bucket/KMS key, and alert destination.
4. Confirm Android/iOS release signing workflow when preparing store builds.
