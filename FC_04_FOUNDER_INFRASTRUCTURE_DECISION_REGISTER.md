# FC-04 Founder Infrastructure Decision Register (`FDR-10`)

Date: 2026-12-28 | *No paid infrastructure selected or provisioned on the founder's behalf.*

| Decision Area | Options | Key Trade-Off | Recommended Next Step |
|---|---|---|---|
| **Production Hosting** | A) Single VPS + Docker Compose; B) Managed container platform (Fly/Render/ECS/GKE) | A is cheaper & simpler; B reduces ops burden & adds managed TLS/scaling | Start with Tier A managed DB + small container host for initial controlled V1 |
| **Database Deployment** | Self-hosted PG16 container vs Managed PG16 | Managed PG16 automates backups, patching, and failover | Managed PG16 preferred for `FD-P04D-01` RPO 24h / RTO 4h |
| **AI Inference (`FDR-06`)** | Dedicated GPU node running Ollama vs Hosted API | Local GPU gives zero egress & fixed cost; hosted API scales faster & avoids 6 GB VRAM ceiling | Decide alongside `PRODUCTION_REASONING_MODEL_EVALUATION.md` |
| **DNS / TLS / WAF** | Cloudflare DNS + TLS + basic WAF | Aligns naturally with Cloudflare R2 (`DEC-070`) | Authorize domain & TLS setup before staging/prod launch |
| **Monitoring & On-Call** | Self-hosted Prometheus/Grafana vs Managed APM | Self-hosted has lower license cost; managed simplifies paging/alerts | Assign accountable on-call owner & alerting channel |
| **Backup Schedule & Budget** | Daily encrypted off-site `pg_dump` (30d) + monthly restore test | Meets approved `FD-P04D-01` policy | Approve monthly infrastructure ceiling (`PRODUCTION_CAPACITY_AND_COST_MODEL.md`) |

*Separate unresolved decisions preserved:* `FDR-02` (`PG16` release approval), `FDR-03` (live isolated R2 authorization), `FDR-08` (physical Android/iOS/TalkBack/VoiceOver/Xcode), `FDR-09` (Windows-only ingest tests), `FDR-11` (legal/privacy sign-off).
