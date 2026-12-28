# Production Capacity, Sizing & Operating Cost Model

Date: 2026-12-28 | *Local measurements only — NO fabricated provider prices or production SLA claims.*

## 1. Preserved Verified Local Baselines (Single Laptop: 20 CPU, 15 GiB RAM, RTX 3050 6 GB)

| Operation | Mode | p50 (ms) | p95 (ms) | Throughput / Notes |
|---|---|---:|---:|---|
| `GET /health` | conc 10×50 | 7.0 | 13.4 | `1,117.1 rps`, `0` err |
| `GET /v1/users/me` | conc 10×50 | 53.9 | 75.5 | `184.6 rps`, `0` err |
| `GET /v1/wardrobe/items` | conc 10×50 | 61.5 | 104.6 | `145.2 ok rps`, `0` err |
| `GET /v1/looks/saved` | seq n=20 | 5.8 | 6.5 | `0` err |
| `GET /v1/looks/for-you?limit=4` | seq n=10 | 6.4 | 9.0 | `0` err |
| `GET /v1/trending?limit=4` | seq n=10 | 2.0 | 2.9 | `0` err |
| `GET /v1/looks/today` | seq n=10 | 6.0 | 10.4 | `0` err |
| `POST /v1/outfits/generate` | seq n=10 | 16.0 | 27.5 | `0` err (deterministic) |
| `POST /v1/assistant/chat` | seq n=3 | 1,542.5 | 1,749.7 | `0` err (live `qwen3-vl:4b-instruct`, `4.5 GB` VRAM) |
| Vision / Garment extraction | single-shot | — | — | `19.35s`–`23.12s` E2E (Ollama `qwen3-vl:4b-instruct`) |

*Assessment:* The development laptop is suitable **only** for local dev/QA — **not** public production hosting.

## 2. Proposed Sizing Tiers (Decision Pending `FDR-10`)

| Tier | App Compute | Database | AI Inference | Media (R2) & Backup |
|---|---|---|---|---|
| **A. Initial Controlled V1** | 2 small containers (`primary` + `canary`) behind Nginx/TLS | Managed PG16 (small HA or single w/ daily encrypted backup) | Either 1 dedicated GPU node or approved hosted LLM/vision API | Private R2 bucket + daily encrypted off-site PG backup (30d) |
| **B. Growing Usage** | Horizontally scaled stateless API + pooler (PgBouncer) | Managed PG16HA w/ read replica | Queued GPU worker pool or scaled hosted API | R2 + CDN w/ strict signed URLs |
| **C. High Concurrent AI** | Auto-scaled API cluster | Partitioned/scaled PG16 + read replicas | Dedicated multi-GPU inference cluster / tiered hosted API | Multi-region backup replication |

## 3. Parameterized Monthly Cost Formula (Unpriced Until Vendor Selection)

```
MonthlyCost =
  FixedInfra(app_compute + db_instance + dns_tls_waf + monitoring)
  + BackupStorage(db_size_gb × retention_factor × backup_unit_price)
  + MediaCost(MAU × avg_media_gb × r2_storage_rate + ops × r2_ops_rate)
  + AICost(MAU × (chat_calls_per_mo × chat_unit_cost + vision_calls_per_mo × vision_unit_cost))
```

*Fill unit rates only after founder selects hosting, AI provider (`FDR-06`), and R2 plan (`FDR-03`).*

## 4. Proposed SLOs (Require Founder Approval)

- Availability: `99.5%` (initial V1 target, proposed)
- Deterministic API latency: `p95 < 300ms` (proposed)
- AI chat response latency: `p95 < 5s` (proposed; depends on `FDR-06` model)
- Error rate (5xx): `< 1%` (proposed)
- Backup freshness: `≤ 24h` (`FD-P04D-01`), RTO `≤ 4h` (`FD-P04D-01`)
