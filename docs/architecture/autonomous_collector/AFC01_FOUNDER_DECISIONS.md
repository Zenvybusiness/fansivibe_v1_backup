# AFC-01 — Founder Decision Register (`APPROVED` — `DEC-083`, 2026-12-30)

**Status:** **`ALL SEVEN ARCHITECTURE DECISIONS APPROVED`** (recorded in `DECISIONS.md` as **`DEC-083`**, 2026-12-30).  
**Chronology note:** AFC-02 through AFC-05 infrastructure was implemented prior to formal sign-off; this register formally ratifies the seven decisions.  
**Scope distinction:**
- **Architecture approval:** **`PASS`**
- **Individual source authorization:** **`PENDING`** (every source must independently pass enrollment & rights validation)
- **Live operational acceptance:** **`BLOCKED`** until real-source verification passes

| ID | Decision | Approved Terms & Conditions | Status |
|---|---|---|---|
| **AFC-D1** | **Multi-source acquisition strategy** | Authorized affiliate/partner feeds, direct brand/supplier catalogues, and permitted zero-key discovery (prefer zero-fixed-cost). Does **not** authorize individual sources, retailer access, or image redistribution. | **`APPROVED`** |
| **AFC-D2** | **Publication operating mode** | **Mode 2** default (autonomous → draft → founder approve); **Mode 1** assisted fallback; **Mode 3** governed auto-publish remains **`DISABLED`** until AFC-12 PASS + separate founder authorization. | **`APPROVED`** |
| **AFC-D3** | **Local AI vision (`qwen3-vl:4b-instruct`)** | Sequential 1-image inference, initial `num_ctx=4096`, bounded output tokens, timeouts, strict JSON validation, evidence-grounded extraction, unknown-field preservation, graceful fallback. **No new model downloads.** | **`APPROVED`** |
| **AFC-D4** | **Persistent orchestration** | PostgreSQL-backed `acquisition_campaigns` / `acquisition_jobs`. **No Redis, Celery, or microservices** without demonstrated need + separate approval. | **`APPROVED`** |
| **AFC-D5** | **Unified roadmap** | Adopt `AFC-02`–`AFC-13`, absorbing `AC-02`–`AC-06` and `WP-05`–`WP-07`. Preserve `WP-01`–`WP-04`; zero duplicate engines. | **`APPROVED`** |
| **AFC-D6** | **Control Center placement** | Place inside existing **Advanced Management**. Preserve `DEC-082` Combined Content Studio design, sidebar, and studios. | **`APPROVED`** |
| **AFC-D7** | **Migration `0055` timing** | Defer until **AFC-10**. Keep `fansivibe_catalogue_dev` at migration **`0054`**. | **`APPROVED`** |

*Amended by **`DEC-084`** (`2026-12-30`): Amazon Creators API is **no longer** a blocker for `AFC-03`–`05`; use Admitad India / authorized sources for autonomous discovery and manual verified SiteStripe links for Amazon offers.*
