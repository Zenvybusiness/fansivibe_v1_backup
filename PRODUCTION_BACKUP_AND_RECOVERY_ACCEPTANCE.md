# Production Backup & Recovery Acceptance (`FD-P04D-01` / `DEC-069`)

Date: 2026-12-28 | **Local Rehearsal: `PASS` | Production Backup Schedule: `NOT ENABLED` (`FDR-10`)**

## 1. Approved Policy (`FD-P04D-01`)

- **RPO:** 24 hours | **RTO:** 4 hours | **Cadence:** Daily | **Retention:** 30 days
- **Security:** Encryption in transit & at rest, isolated off-site storage, monthly isolated restore verification.
- **Migration rule (`DEC-069`):** Forward-only (no `alembic downgrade` below `0047`; `0046` guard intact).

## 2. Executed Isolated PG16 Evidence (`fc04_backup_restore_seeded.log`)

- Fresh disposable `postgres:16-alpine` (`fansivibe-fc04-pg16`, removed after run; host PG18 & staging untouched).
- Migrated `0001 → 0052`; seeded via FastAPI (`1` user, `2` wardrobe items, `1` saved look).
- `pg_dump -Fc`: **`152 ms`**, **`167,085 bytes`**, SHA-256 `6111a745699bfb5e3677cc176e1901945e644f690efc4137128b0d1fa9e9a630`.
- `pg_restore --no-owner` into clean `fansivibe_dst`: **`486 ms`**.
- **Parity verified:** `alembic_version` `0052 == 0052`; row counts `(users, wardrobe_items, saved_looks)` `1,2,1 == 1,2,1`; **`ORPHAN_WARDROBE_FKS=0`**.
- Unit suite `tests/test_pg_backup.py`: **`3/3 PASS`** (fail-closed missing URL, checksum/tamper detection, retention dry-run/apply).

*Note: Local sub-second timings verify procedure & integrity only — they do NOT prove production RPO/RTO compliance at customer scale.*

## 3. Production Recovery Scenarios

- **Failed migration / corruption / accidental data loss:** Stop writes → restore latest verified encrypted dump to clean DB → verify `alembic_version`, row counts, FKs, and post-backup deletion reconciliation → cut over connection string.
- **Media/DB consistency:** Reconcile R2 object keys against DB metadata records after restore so deleted customer media is never re-exposed.
