# D2.C1 — Shared Representation and Schema Dependencies

**Scope:** Read-only assessment of Face (Task D) and Hair/Beard Construction (Task E) representation against existing FFO schemas (`hair.schema.json`, `grooming.schema.json`, `knowledge_document.schema.json`) and KP4 R1 / AD-1.

---

## 1. Face Knowledge Representation (Task D — KE5 & KP4 R1)

### 1.1 Linked-Completion Approval Status
- **KP4 R1 (`KP4_FINAL_PILOT_DECISION_DOCUMENT.md`)** is **prepared for founder approval, not yet approved or implemented**.
- Currently `entity_kind == "face"` count in the authoritative corpus is **0**.

### 1.2 Facial Attributes & Principles Represented Inside Existing Rules
- Reusable facial principles already exist inside draft `hair` and `grooming` rules via `payload.when`, `payload.effect`, and `claims[]`, including:
  - `rule-hair-fringe-brow-coverage` (forehead/eyebrow coverage vs fringe direction/position).
  - `rule-hair-face-framing-layer-endpoint`, `rule-hair-crown-side-volume`, `rule-hair-part-placement`.
  - `rule-grooming-facial-visual-effects` (lower-face silhouette, jaw perimeter, chin, cheeks, upper lip, sideburn-to-hair join; 11 claims).
  - `rule-general-grooming-facial-and-neck-boundaries`, `rule-general-grooming-practice-face-and-neck`.
- **Claim Evidence Status:** All face-related rules are `draft` (`provenance.confidence: null`, `review: null`). Sampled face rules (`rule-hair-fringe-brow-coverage`, `rule-grooming-facial-visual-effects`) carry `evidence_refs: []` (0 bibliographic references), so real-world support is not yet established.

### 1.3 What Can Be Expressed Without Standalone Face Entities
- **Expressible via linked-completion:** Conditional visual-effect tendencies (e.g., how fringe placement interacts with visible forehead/brow zones; how beard outline/length/edge affects lower-face visual silhouette) can be expressed as `when.*` / `effect` / `claims[]` on `hair` and `grooming` rules and terms without creating a standalone `face` entity store.
- **Unsupported Evaluator Requirements:**
  1. Authoritative real-mode evaluation in `face_evaluation.py` (blocked by `draft` status, `APP-01..04`, and `0` K4 reviews).
  2. Quantitative facial geometry/proportion rules (e.g., anatomical cheekbone width, forehead height measurements) — blocked by `APP-01..03` and missing validated measurement schemas.
  3. Reconciled `term-grooming-anchor-beard` face-relationship completion (PILOT-01 deferred due to Batch 03 overlap).

---

## 2. Hair and Beard Construction Representation (Task E — `hair.schema.json` & `grooming.schema.json`)

### 2.1 Classification of Construction Fields

1. **Existing Structured Information Sufficient for Evaluation (once reviewed/published):**
   - **Hair (`hair.schema.json` `payload.profile`):** `family` (12 enums), `construction_class` (4 enums), `construction.regions` (11 regions: `front`, `fringe`, `top`, `crown`, `temples`, `sides`, `back`, `nape`, `sideburn_transition`, `perimeter`, `internal_layers` with `direction`, `length: compact|retained`, `volume: lifted|weight_line`, `connection: blended|disconnected|connected_to_nape`, `transition: tapered|faded`, `arrangement`), `variation_axes`, and `claim_references`.
   - **Grooming (`grooming.schema.json` `payload.profile`):** `family` (9 enums), `construction_class` (`shaved|trimmed|grown|styled`), `construction.regions` (9 regions: `cheeks`, `jawline`, `chin`, `moustache`, `connectors`, `sideburns`, `under_lip`, `neckline`, `overall` with `coverage: full|partial|none`, `length: stubble|short|medium|long`, `volume: compact|full`, `connection: connected|disconnected`, `edge: defined|natural`, `transition: faded|tapered`), `outline`, `moustache_style`, `edge`, `finish`, `variation_axes`, `modifier_applicability`, `claim_references`.

2. **Existing Qualitative Information Requiring Approved Executable Semantics:**
   - Mapping FFO categorical enums (`length: compact|retained` in hair; `length: stubble|short|medium|long` and `coverage: full|partial|none` in grooming) to Module 2 personal observations (`hair_length_cm` / `hair_length_category`, `beard_length_cm` / `beard_length_category`, `beard_coverage_pattern`) without inventing arbitrary numeric cm cutoffs.
   - Qualitative maintenance, transformation, hairline, and growth rules (`rule-hairstyle-feasibility-*`, `rule-grooming-maintenance-practicality`, `rule-grooming-growth-requirements`) — require approved qualitative compatibility semantics rather than converting text to arbitrary minutes.

3. **Actual Missing Representation (Joint Schema Decision Candidates):**
   - **Hair texture applicability:** `hair.schema.json` has only top-level free-text `texture: string` and no structured `allowed_textures` or texture-behavior field inside `payload.profile`.
   - **Hair & beard density applicability:** Neither `hair.schema.json` nor `grooming.schema.json` has a structured density requirement/suitability field inside `payload.profile`.
   - **Structured maintenance cadence/effort:** Both domains describe maintenance only in prose or qualitative rules; neither has a structured cadence/effort band (do **not** force arbitrary `required_daily_minutes`).
   - **Regional personal observations (Module 2):** User Model has overall hair/beard length and coverage only, not region-by-region observations matching `construction.regions`.

4. **Synthetic-Only Fields (No Established Real Knowledge Requirement):**
   - `SyntheticHairstyleConstraintSpec`: `min_length_cm`, `regional_length_requirements` (float cm map), `required_daily_minutes`, `incompatible_cowlick`.
   - `SyntheticGroomingConstraintSpec`: `min_length_cm`, `regional_length_requirements` (float cm map), `required_daily_minutes`, `required_density` numeric assumptions.
   - These exist strictly to verify Module 4's isolated comparison mechanisms and **must not** be promoted into mandatory FFO schema fields (e.g., do not mandate cm thresholds for every style or convert textual maintenance to arbitrary minutes).

## 3. Governance Rule
All shared schema extensions (`hair.schema.json`, `grooming.schema.json`, User Model regional fields) require separate joint approval between Module 3 and Module 4 founders before implementation.
