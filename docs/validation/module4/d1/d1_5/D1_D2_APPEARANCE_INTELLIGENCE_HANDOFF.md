# D1 → D2 Appearance Intelligence Handoff

## 1. D2 Readiness Summary

D1's shared `DecisionContext`, `ContextBuilder`, `KnowledgeResolver`, and internal `hairstyle_consumer` / `grooming_consumer` boundaries are ready to support **Module 4 D2 — Appearance Intelligence**.

## 2. Appearance Domain Readiness & Dependencies

- **Personal Appearance Baseline:** `FaceProfileSnapshot`, `HairProfileSnapshot`, `BeardGroomingSnapshot`, `SkinProfileSnapshot`, `BodyProfileSnapshot`, `AttributeEvidenceSnapshot`, and `ResolutionTrace` are all resolved in D1. Missing: cross-attribute baseline synthesis and current-vs-desired appearance comparison.
- **Face & Facial Proportions:** `face_shape` (canonicalized) is consumed by `analysis_rules` / `grooming_rules` via `_BOOSTS` code constants. G1 descriptors (`forehead_height_category`, `jawline_shape`, `chin_shape`, `cheekbone_prominence`, `hairline_boundary_shape`) and `facial_profile_subjects` are represented/resolved in D1 but unconsumed. **Dependencies:** `APP-01..04`, **KE5** (0 canonical face entities currently in FFO).
- **Hairstyle Intelligence:** `HAIRSTYLE_LOOKS` operational catalog consumed; 11 `hair.*` attributes represented/resolved but unconsumed by evaluator (`M4-2`). **Dependencies:** **KE6** hair batch expansion, `K7` internal-only (`DEC-035`) / `K8` gate.
- **Beard & Grooming Intelligence:** `GROOMING_LOOKS` operational catalog + `requested_beard_style` consumed; `beard_present=False` atomically clears 7 `BEARD_DETAILS`, but evaluator ignores `beard.*` (`M4-1`). **Dependencies:** **KE7** beard and grooming batch, `APP-05..07`, `K8` gate.
- **Skin Appearance:** `skin_tone` (`_STYLE_SCALARS` `w00..w05`/`c00..c05`) + 4 G3 fields represented/resolved; unconsumed by evaluators (`GAP-14`). **Dependencies:** `APP-08` (non-medical appearance boundaries), unassigned future skin knowledge expansion.
- **Body Appearance:** `body_type`, `body_shape`, 11 measurements, and `compute_body_proportions` represented/resolved; unconsumed by evaluators (`GAP-14`). **Dependencies:** `POL-13/14`, unassigned future body knowledge expansion.
- **Combined Appearance Harmony:** Face+hair, face+beard, hair+beard, skin+color, body+silhouette, goals (`POL-15`), and maintenance (`POL-18`) remain unimplemented in evaluators.

## 3. Recommended First D2 Package

- **D2.1 — Hairstyle & Grooming Feasibility + G1/Hair/Beard Signal Integration (Internal/Test-Only):**
  1. Distinguish aesthetic compatibility, physical/construction feasibility (using `hair.*` / `beard.*` + `beard_present` guard), maintenance feasibility (`POL-18` bounded or advisory), personal preference, evidence quality, and unknown information.
  2. Keep `K8` dormant for customer traffic until professional review & `TrustAnchor` are authorized; verify with safe synthetic fixtures.
