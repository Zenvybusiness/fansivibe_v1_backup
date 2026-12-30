# AFC-01 — Unified Implementation Roadmap (Reconciled with WP & AC)

**Date:** 2026-12-30  
**Principle:** One linear roadmap with **zero duplicate implementation** across `WP-01..WP-07`, `AC-01..AC-06`, and `AFC-01..AFC-13`.

| Stage | Scope | Reconciled With | Existing Code Reused | Proposed Additions | New Migration? | Completion Criteria |
|---|---|---|---|---|---|---|
| **AFC-01** | Architecture & feasibility | **Supersedes/encompasses `AC-01`** | Full repo audit | 14 `AFC01_*.md` docs | No | Founder approves `AFC01_FOUNDER_DECISIONS.md` |
| **AFC-02** | Collection planner | New | `catalogue_contract.py`, `catalogue_service.py` | Gap-analysis planner (targets vs DB coverage) | No | Emits deterministic slot plan from category targets |
| **AFC-03** | Autonomous discovery | New (depends on authorized sources!) | `source_acquisition.py` | Authorized feed/API/allowlisted-D2C discovery adapters + DNS/redirect SSRF guard | No | Discovers permitted URLs; fails closed on blocks |
| **AFC-04** | Product acquisition | **Absorbs `AC-02` & `AC-03`** | `source_acquisition.py`, `catalogue_workbook.py`, `llm_backend.py`, `ollama_reasoner.py` | `url_metadata_extractor.py` + `screenshot_product_extractor.py` (`qwen3-vl:4b-instruct`) + CSV mapper | No | Modes A/B/C emit JSON v1.0 + `field_evidence` |
| **AFC-05** | Visual acquisition | Extends `WP-02 / WP-02V` | `catalogue_service.py`, R2 adapter | Automated rights-gated download/hash/thumb only for `approved_for_public` licensed assets | No | Blocks unlicensed media; enforces variant ownership |
| **AFC-06** | Identity & cross-retailer discovery | Extends `WP-01` & `WP-04` | `fashion_matching.py`, `match_candidates.py` | Cross-retailer search orchestrator (authorized sources only) + expanded eval set | No | `0` false merges; hard conflicts held in WP-04 |
| **AFC-07** | Fashion intelligence enrichment | Extends `VC-06` | `catalogue_intelligence.py` | Grounded draft guidance helper (read-only M3/M4) | No | Facts separated from guidance; zero M3/M4 changes |
| **AFC-08** | Quality gate & template payload | Extends `WP-03` | `catalogue_service.py`, Flutter templates | B8 11-gate validator + exception bucketing | No | Incomplete/unlicensed items blocked deterministically |
| **AFC-09** | Customer card & publication | Extends `VC-05` & `DEC-082` | `admin_catalogue.py`, Flutter Discover/Stylist/Wardrobe/Home/Saved | Mode 2 batch approval; Mode 3 stays disabled | No | Valid records render in actual Flutter app |
| **AFC-10** | Orchestration & Control Center | **Absorbs `AC-04` & `AC-05`** | `admin_studio/public/*`, `catalogue_audit_events` | PG-backed `acquisition_campaigns` + `acquisition_jobs` worker + Control Center UI | **Yes (`0055`, needs approval)** | Restart/lease recovery, kill switches, pause/resume, CDP PASS |
| **AFC-11** | Maintenance & affiliates | **Absorbs `WP-05`, `WP-06`, `WP-07`** | `retailer_offers`, `offer_price_history` | Offer refresh, broken-link/stale exclusion, price comparison, approved affiliate redirects | Optional | Stale offers excluded; rights takedown verified |
| **AFC-12** | Real-product E2E acceptance | **Absorbs `AC-06` + `BHI-PILOT-01`** | All above | 19-step acceptance report on 5 real shirts | No | Honest `PASS` / `PARTIAL` / `BLOCKED` verdict |
| **AFC-13** | Controlled catalogue scaling | Post-AFC-12 | All above | Staged expansion (15 → 100+ verified items) | No | Only after founder approves AFC-12 |
