# D2.8 — Final Appearance Quality Blueprint

**Scope:** Module 4 D2 (Appearance Intelligence) combined verification, internal closure, and D3 Fashion Intelligence readiness.
**Status:** Verified against actual repository source (`module4-decision-engine`, HEAD `17fce3db711ad7a51cd57103b863e2de246fa40c` + D2.8 local precomputed-binding correction).

## 1. D2 Acceptance Scope

D2 Appearance Intelligence covers seven coordinated layers built on D1 (`DecisionContext`, `ContextBuilder`, `KnowledgeResolver`, `CombinedDecisionInput`, `SharedDecisionSession`):

1. **Shared Appearance Evaluation (`D2.1`):** `AppearanceResolvedInputBoundary`, `DimensionEvaluation` (12-status non-scored contract), compatibility vs feasibility separation, `SyntheticConstraintSpec` isolation.
2. **Face Intelligence (`D2.2`):** Six categorical facial attributes, experimental uncalibrated `facial_profile_subjects` (`APP-03`), `FacialRelationshipQuery`, `APP-01..04` enforcement, linked `KE5` representation.
3. **Hairstyle Intelligence (`D2.3`):** Eleven hair attributes, 10 evaluation dimensions, candidate construction boundaries, `isolated_test_only` vs `real` vs `synthetic` authorization classification.
4. **Beard and Grooming Intelligence (`D2.4`):** Eight beard attributes, `beard_present` tri-state (`True`/`False`/`None`) with 7-field atomic clearing, 12 evaluation dimensions, `beard` vs `grooming` journey separation.
5. **Skin Appearance Intelligence (`D2.5`):** Five skin attributes (`skin_tone` `w00..w05`/`c00..c05`, `skin_undertone`, `skin_surface_appearance`, `skin_visible_texture`, `skin_tone_evenness`), 9 non-scored dimensions, `INFORMATION_AVAILABLE` semantics, structural `APP-08` non-medical allowlist (`ALLOWED_NON_MEDICAL_SCOPES`).
6. **Body Appearance Intelligence (`D2.6`):** Sixteen body fields (11 positive-cm measurements, `body_type`, `body_shape`, `torso_leg_proportion`, `shoulder_slope`, `usual_posture_appearance`), 3 derived proportions (`manual_cm_ratio_v1`), 11 non-scored dimensions, `POL-13`/`POL-14` and structural `ALLOWED_BODY_EVALUATION_SCOPES` non-medical posture boundary.
7. **Combined Appearance Harmony (`D2.7`):** `CombinedAppearanceRequest`, `CombinedAppearanceInputBoundary`, shared owner/snapshot/trace consistency, `precomputed_face_result` material binding (hardened in D2.8), optional-domain applicability (`not_evaluated`), non-additive maintenance (`POL-18`), `CombinedAuthorizationSummary` (no widening), non-scored `CombinedAppearanceOutcomeSummary`.

## 2. Explicit Separation of Completion Levels

D2.8 strictly separates three completion levels:

1. **Internal Appearance Evaluation Foundation:** Pure-domain contracts, evidence/uncertainty preservation, fail-closed authorization, context/candidate binding, and legacy parity.
2. **Real Authoritative Appearance Intelligence:** Authoritative eligible FFO rules consumed (`0` currently), real compatibility/construction/maintenance/cross-domain evaluation (blocked on `KE5–KE9A` draft knowledge, `0` K4 reviews, `APP-01..08`, `POL-13..15`, `POL-17..19`, and `TrustAnchor`).
3. **Customer-Facing Production Readiness:** Router wiring, DB-backed integration, HTTP auth, browser/Flutter E2E, production trust, and K8–K14 gate activation (all dormant/blocked).
