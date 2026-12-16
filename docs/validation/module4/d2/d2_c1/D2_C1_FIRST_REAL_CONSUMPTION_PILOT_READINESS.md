# D2.C1 — First Real Knowledge-Consumption Pilot Readiness

**Purpose:** Identify the smallest bounded candidate appearance evaluation that could transition from isolated verification to actual supported knowledge consumption once its dependencies are satisfied.  
**Important:** **No current candidate is ready** for authoritative customer-eligible evaluation today. This document defines a future pilot target, not an executable evaluation.

---

## 1. Selected Bounded Pilot Candidate: Fringe–Forehead Visibility Check (`hair-blunt-fringe-crop` + `rule-hair-fringe-brow-coverage`)

### Why This Candidate Is the Smallest Bounded Choice
- Involves **one** verified manual personal attribute already in `DecisionContext`: `appearance.face.forehead_height_category` (G1 manual descriptor) — or `hair.hairline_boundary_shape`.
- Involves **one** existing canonical FFO hairstyle term (`term-hair-blunt-fringe-crop`, already staged in Batch 03 `ca001a24e54c78b3` with no new identity minting required) and **one** existing qualitative FFO rule (`rule-hair-fringe-brow-coverage`, rev 1).
- Exercises **one** qualitative visual-effect claim (`hair-fringe-brow-coverage`, `observable_characteristic`, `support: supported`) without requiring numeric cm thresholds, biological growth inference, or a standalone KE5 `face` entity store.

### Exact Dependency Checklist Before Pilot Execution

| Dependency | Requirement | Current State | Blocker |
|---|---|---|---|
| **Personal Information** | `appearance.face.forehead_height_category` (manual G1 descriptor) | Already represented and resolved in `DecisionContext` (`FaceProfileSnapshot`) | `APP-01` policy gate blocks automated/detailed forehead evaluation |
| **Knowledge Identity** | `term-hair-blunt-fringe-crop` + `rule-hair-fringe-brow-coverage` | Both exist as `draft` in corpus; `term-hair-blunt-fringe-crop` staged in Batch 03 | Draft status; operational look mapping is not `exact_construction_equivalent` |
| **Rule Semantics** | Qualitative `when.styling_variable` / `when.visible_zone` / `effect` | Present as prose in `rule-hair-fringe-brow-coverage` | Requires approved qualitative consumption contract in `face_evaluation.py` / `hairstyle_evaluation.py` |
| **Evidence** | Full-source bibliographic inspection for `hair-fringe-brow-coverage` | Currently `evidence_refs: []` (0 refs) and Batch 03 claims are excerpt-only | Full-source inspection + non-empty `evidence_refs` required |
| **Professional Review** | K4 claim review recorded on current revision | `review: None` (0 reviewers in register) | Qualified reviewer register + signed K4 review |
| **Policy Approval** | `APP-01` (forehead/hairline scope) + `APP-04` (non-scoring qualitative guidance boundary) + KP4 R1 (linked-completion route) | All `Blocked` / `Prepared for founder approval` | Founder approval of KP4 R1 and `APP-01`/`APP-04` qualitative scope |
| **Usage Authorization** | `TrustAnchor` + signed K15.3/K6.3C1 receipt bundle (`review` + `usage` + `release` digests) + `K7`/`K8` gate | No production `TrustAnchor`; `K8–K14` gates `None` | Separate governance & release authorization |
| **Evaluator Mapping** | Map `term-hair-blunt-fringe-crop` -> `rule-hair-fringe-brow-coverage` in `hairstyle_evaluation.py` / `face_evaluation.py` | Currently only `test_only` receipt path exercised in `test_face_evaluation.py` | Real-mode mapping once above gates pass |
| **Expected Verification Method** | Identical-input baseline vs candidate diff (KE18) attributing finding change to `rule-hair-fringe-brow-coverage` without altering legacy scores/ranking | Isolated fixture test exists in `test_face_evaluation.py` | Re-run with reviewed/published snapshot + non-test receipt |

---

## 2. Secondary Bounded Candidate (Beard/Grooming): `term-grooming-chin-strap-beard` + `rule-grooming-facial-visual-effects` (`jaw-edge-definition`)
- **Why secondary:** `grooming-chin-strap-beard` already has at least one full-inspected source in Batch 03 (`EV-9050..9052`), and `rule-grooming-facial-visual-effects` has claim `jaw-edge-definition` (`support: supported`), **but** it depends on `APP-03` (`jawline_shape` / `facial_profile_subjects` + `EXT-07` validation) and `evidence_refs` backfill (`refs: 0` currently).
