# Production Monitoring & Incident Response Guide

Date: 2026-12-28 | Scrape config: `backend/deploy/prometheus/prometheus.yml` (`15s` interval, internal `:9090` only).  
*Proposed alert thresholds below require founder approval (`FDR-10`) — not active prod alerts.*

## 1. Proposed Alert Definitions

| Condition | Signal / Metric | Proposed Threshold | Window | Severity | Action |
|---|---|---|---|---|---|
| API outage | `/health` probe / HTTP 5xx | `5xx > 2%` or probe fail | `2m` | P1 | Page on-call; check proxy/container/DB |
| High latency | Request p95 (deterministic) | `p95 > 500ms` | `5m` | P2 | Check slow queries, pool, CPU |
| DB unavailable / pool saturation | `/ready` DB check | Fail or pool > 85% | `1m` | P1 | Inspect PG logs, restart stuck workers |
| AI provider outage / timeout | Ollama probe & timeout rate | Probe down or `> 10%` timeout | `5m` | P2 | Verify GPU/VRAM/Ollama; deterministic endpoints stay live |
| Media storage failure | R2 5xx / timeout count | `> 5%` upload/get errors | `5m` | P2 | Check R2 status, credentials, endpoint |
| Auth / abuse spike | `401`/`429` surge | `> 5×` baseline | `5m` | P2 | Inspect rate-limit logs & WAF |
| Backup failure | `pg_backup.py` exit != 0 | Any missed daily run | `24h` | P1 | Re-run backup manually; investigate disk/auth |
| Disk exhaustion | Volume usage | `> 85%` | `5m` | P1 | Prune safe logs/temps; expand volume |

*Privacy invariant:* Logs/metrics never record passwords, bearer tokens, secret keys, or raw private customer media.

## 2. Incident Response Sequence

`Detect → Assess impact → Contain (canary rollback / disable failing provider) → Recover (restore or forward-fix) → Verify (/health, /ready, key journeys) → Document root cause.`  
Assign accountable on-call owner prior to launch (`FDR-10`).
