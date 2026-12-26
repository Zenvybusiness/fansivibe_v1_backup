# AUDIT-09 — Dependency and Remediation Plan (Proposal Only)

> **No changes have been implemented.** This is a read-only, dependency-ordered execution plan awaiting explicit founder authorization.

## Phase 1 — Unblock `main` & Restore Architecture Baseline (Immediate, P0)
1. **Resolve committed merge conflict in `backend/app/application/outfits.py` (`GAP-P0-01`, `GAP-P0-02`)**
   - Preserve `never_recommend_aesthetics` hard exclusion while keeping `disliked_colors` out of hard exclusions (matching line-252 docstring & POL-DQR-02; removes undefined `col` bug).
   - Verify `python -m pytest` passes on the full CI backend list.
2. **Add missing approved specs to `docs/expected_product/` (`GAP-P0-03`)**
   - Commit `D07-R1.6`, `D07-R1.7`, and standalone `D08` (Production Requirements with approved numerical thresholds).
3. **Complete semantic audit gates (`GAP-P2-01`, `GAP-P2-02`)**
   - Confirm D05 master screen inventory and resolve D06-R1.8-B provisional entries required for launch.

## Phase 2 — Restore Full Automated Verification (P1)
4. **Run Flutter `3.35.7` analyze & test suite (`GAP-P1-01`)** on CI or developer host (including `dqr01_batch7_preferences_test.dart`, Profile, Discover, Outfits, Wardrobe).
5. **Run isolated PostgreSQL 16/18 test suite (`GAP-P1-01`)** against `0051 (head)`, including `test_personal_data_export.py` (confirming `scan_stylist_context` fix) and the 37 DQR-01 DB-backed tests.

## Phase 3 — Close Core Product & Intelligence Gaps (P1)
6. **Close `WD-CLOSE-04` P1 items (`GAP-P1-05`):** extraction-save E2E, Outfit Builder NL fallback, Stylist mandatory-anchor enforcement, migration `0046` downgrade safety review.
7. **Wire unified M5 quality-gate orchestration (`GAP-P1-02`)** covering `QG01`–`QG08` outcomes (pass / pass-with-limitations / re-evaluate / request-info / reject).
8. **Connect outfit-wear evidence (`0049`) to `LearningService` / `UserModel` (`GAP-P1-04`)** with reversible, conservative semantics (wear ≠ satisfaction).
9. **Authorize & promote eligible fashion knowledge (`GAP-P1-03`)** only after founder/steward review; populate trend observation pipeline if in launch scope.

## Phase 4 — Staging, Devices & Production Launch Readiness (P0/P1)
10. **Approve & provision staging infrastructure (`GAP-P0-04`)** per `docs/ops/STAGING_INFRASTRUCTURE_DECISION.md` (Option 2 balanced staging: hardened Compose, TLS, private R2, encrypted isolated backups, alert routing, on-demand AI).
11. **Execute physical Android & iOS QA (`GAP-P1-06`)** covering real camera permissions, Scan My Outfit, Try-On, auth/session lifecycle, and signing.
12. **Re-run `AUDIT-06` and `AUDIT-07`** against real `D07-R1.6`/`R1.7` and `D08` thresholds before authorizing release.

## Dependency Chain
`Phase 1 (outfits.py + D07/D08 specs)` → `Phase 2 (CI/Flutter/PG verification)` → `Phase 3 (P1 product/M5/M2/knowledge closures)` → `Phase 4 (Staging + physical devices + D08 sign-off)`
