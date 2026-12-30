# AFC-01 — Complete End-to-End Acceptance Plan (AFC-12)

**Date:** 2026-12-30  
**Pilot Instruction (Category-Level Only):** *"Collect five real men's shirts across suitable styles and budgets."* (Zero founder-supplied individual product URLs for the primary autonomous path.)

## 1. Mandatory 19-Step Acceptance Checklist
1. Autonomous campaign creation from category/budget targets.
2. Autonomous discovery of real product-specific HTTPS URLs (from authorized sources).
3. Permitted acquisition of verified product facts (no invented fields).
4. Authorized product image acquisition & rights verification (no unlicensed rehosting).
5. Correct variant association (`visual_assets.variant_id`, zero cross-color bleed).
6. Duplicate prevention (`(source_id, source_product_id)` + SHA-256 media hash).
7. Cross-retailer identity resolution (incl. **≥1 independently verified same-product cross-retailer pair** with matching article/variant evidence).
8. Grounded M3 fashion intelligence enrichment (facts kept separate from guidance).
9. Complete valid catalogue record creation (passes all 11 B8 gates).
10. Approved PostgreSQL 16 (`fansivibe_catalogue_dev`) & private R2 (`fansivibe-media-dev`) persistence.
11. Existing Flutter product card & detail template rendering (no per-product Dart codegen).
12. Actual Flutter Discover customer interaction (gallery, color/size chips, offers).
13. Actual AI Stylist product retrieval & context handoff.
14. Wardrobe compatibility evaluation (dynamic M2/M4, zero fabricated %).
15. Correct product-specific HTTPS buying links.
16. Offer freshness handling (14-day TTL exclusion).
17. Worker restart & lease recovery (kills worker mid-job, verifies zero lost/duplicate records).
18. Rights takedown & unpublication (`DEC-079` saved-reference retention + immediate media block).
19. Failure & exception handling (blocked `503`/CAPTCHA, missing specs, unlicensed media routed cleanly to Exception Queue).

## 2. Measured Metrics (Report Attempted / Eligible / Blocked / Published Separately)
- Autonomous discovery yield (`discovered / target`)
- Verified field accuracy vs manual ground truth
- Mandatory field completeness %
- Hallucinated / incorrect fact count (target: **`0`**)
- Exact-match precision & false-merge count (target: **`0` false merges**)
- Authorized image coverage %
- Valid HTTPS buying-link rate %
- Customer rendering pass rate %
- End-to-end completion rate %
- Processing time & founder intervention time vs manual entry
- Failure recovery pass rate
- Host CPU, RAM, VRAM, storage, and network usage

## 3. Verdict Criteria
- **`PASS`:** 5/5 real eligible shirts published with verified facts, authorized R2 images, valid links, zero false merges, zero hallucinated specs, and verified Flutter rendering + restart/takedown tests.
- **`PARTIAL`:** Pipeline works end-to-end on authorized sources (e.g. 2–4/5 shirts or D2C subset), while blocked sources (Amazon/Myntra) are accurately reported as `BLOCKED` without bypass.
- **`BLOCKED`:** Zero authorized sources/image licenses enrolled, preventing rights-safe real publication (exact current zero-key state on Amazon/Myntra!).
