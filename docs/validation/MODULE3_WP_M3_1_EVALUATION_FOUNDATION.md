# Module 3 / WP-M3-1 — Appearance Intelligence Evaluation Foundation & EXT-07 Readiness

**Date:** 2026-12-11  
**Branch & Baseline:** `module4-decision-engine` at HEAD `2791734a6983da5fe9847b89fe8a3a04bc8c9a7d`  
**Module Status:**
- Module 2 independent implementation scope: **CLOSED** (full production & cross-module closure remains pending/gated).
- Module 3 (Appearance Intelligence): **ACTIVE** (WP-M3-1 Evaluation Foundation).
- Module 4 D12: **PAUSED** (`K8–K14` dormant fail-closed, `SharedDecisionSession` unwired).
- Module 5: **UNSTARTED**.

---

## 1. EXT-07 Evaluation Protocol

EXT-07 evaluates appearance extraction accuracy, abstention discipline, repeatability, evidence completeness, and runtime reliability across five appearance domains and image-condition variations.

### 1.1 Coverage Requirements
- **Face:** All 6 canonical `faceShape` classes (`oval`, `round`, `square`, `heart`, `diamond`, `rectangular`), facial proportion variation, forehead height & hairline visibility, jawline/chin variation, cheekbone prominence variation.
- **Hair:** All 4 `hairType` classes (`straight`, `wavy`, `curly`, `coily`), `hairDensity` (`sparse`, `medium`, `dense`), `hairLengthCategory` (`very_short`..`very_long`), `hairColor` (10 canonical values), `hairlineBoundaryShape` (`straight`, `rounded`, `m_shaped`, `other`), and partial visibility/headwear.
- **Beard:** `beardPresent` (`true` and clearly bare `false`), `beardDensity` (`sparse`, `medium`, `dense`), `beardLengthCategory` (`stubble`, `short`, `medium`, `long`), `beardColor`, and lower-face occlusion.
- **Skin:** Canonical `skinTone` codes (`w00–w05`, `c00–c05`) **only** under an approved calibrated visual reference; lighting and color-balance variation; makeup/filter abstention.
- **Body:** `bodyType` (`slim`, `average`, `curvy`, `plus`) and `bodyShape` (`rectangle`, `triangle`, `inverted_triangle`, `hourglass`, `oval`), proportion & posture variation, ordinary vs loose clothing coverage, camera perspective variation, and physical measurement references (`cm`) where measurement estimation is evaluated.
- **Image-Condition Variation:** Frontal suitable, non-frontal pose (yaw/pitch/roll), poor/uneven lighting, blur, low resolution (`<48px` face width), partial occlusion, multiple people, unsuitable framing, and missing relevant regions.

### 1.2 Assessability & Abstention Rule
An attribute is **assessable** only when the relevant anatomical/visual region is unobstructed, in-frame, adequately lit, and within pose/resolution bounds. Unsuitable images MUST result in abstention (`insufficient_evidence`, `no_face_detected`, `ambiguous_subject`, or omitted observation), never fabricated predictions.

---

## 2. Representative Fixture Governance

Every fixture in an EXT-07 manifest (`AppearanceFixtureManifest`) requires:
- `fixture_id` & `asset_sha256` (no raw filesystem paths or PII in reports).
- `fixture_category`: `synthetic_contract` | `synthetic_robustness` | `representative_human` | `calibrated_reference`.
- `evaluation_split`: `contract_only` | `calibration` | `held_out`.
- `subject_pseudonym`: Enforced anti-leakage check preventing the same person's images from appearing in both `calibration` and `held_out` splits.
- `consent_status`: `representative_human` fixtures MUST carry `consented_authorized` (no fabricated consent; existing 17 local JPEGs in `/home/tony/fansivibe-model-tests/face_landmarker/validation_images/` remain excluded until owner authorization and provenance are documented).
- `retention_policy`: Ephemeral/no-raw-image-persistence in production; evaluation store isolated with explicit deletion rights.

---

## 3. Ground-Truth & Skin-Tone Reference Specifications

- **Categorical Descriptors (`faceShape`, `bodyShape`, `hairDensity`, etc.):** Require independent multi-reviewer labels (minimum 2–3 trained reviewers) with recorded `reviewer_agreement`; disputed or ambiguous cases are tagged `ground_truth_status="ambiguous"` or `"disputed"` and never treated as single-truth. Model outputs are **never** used as ground truth.
- **Physical Measurements (`cm` / proportions):** Require direct physical tape/caliper or calibrated photogrammetry ground truth with explicit units (`cm`) and measurement uncertainty.
- **Skin-Tone Reference (`FANSIVIBE_VISION_SKIN_REFERENCE`):**
  - Expected format: JSON mapping `{"w00": "<description>", ..., "c05": "<description>"}` validated by `app.domain.skin_body_observations.approved_reference()`.
  - Current status: Defaults to `{}` (empty), causing intentional fail-closed abstention (`Omit "skin_tone": no approved visual shade reference is available`).
  - Requirement: An independently calibrated, lighting-normalized visual shade reference for `w00–w05` and `c00–c05` must be approved by the project owner before skin-tone extraction can be enabled or scored. Fitzpatrick sunburn scales must NOT be mapped as direct skin-color ground truth.

---

## 4. Proposed Acceptance Thresholds (Unapproved — For Owner Review)

| Domain | Min Assessable Coverage | Min Supported Accuracy | Min Appropriate Abstention | Max Incorrect Confident Rate | Min Repeatability (≥3 runs) |
|---|---:|---:|---:|---:|---:|
| **Face** (`faceShape`, core geometry) | 80% | 90% (faceShape) | 90% | 5% | 90% |
| **Hair** (`hairType`, `hairDensity`, etc.) | 80% | 85% | 90% | 8% | 90% |
| **Beard** (`beardPresent`, details) | 80% | 85% (90% presence) | 90% | 5% | 90% |
| **Skin** (`skinTone`) | 80% | *Deferred until ref approved* | 95% | 3% | 90% |
| **Body** (`bodyType`, `bodyShape`) | 80% | 85% | 90% | 8% | 90% |

*All thresholds are proposals only; never tuned against held-out sets.*

---

## 5. Representative Dataset Acquisition Plan (Blocked on Owner Authorization)

1. **Minimum Useful Pilot Coverage:** ≥10–15 consented subjects per `faceShape` class (≥60–90 face captures), ≥15 per `hairType` (`straight`/`wavy`/`curly`/`coily`), ≥20 bare-face + ≥20 bearded captures across densities/lengths, ≥10 per `bodyType`/`bodyShape` in ordinary clothing, plus matched negative/unsuitable controls (angle, blur, low-light, occlusion, multi-subject).
2. **Sample-Size Justification:** At 15–20 independent subjects per class, 95% Wilson confidence intervals have half-width ≈ ±15–20% (sufficient to detect severe regressions like 0% emission, before scaling to ≥50/class for narrow ±10% intervals).
3. **Independent Module 3 Work That Can Proceed Now:**
   - **M3-2 (Suitability & Preprocessing Unification):** Image quality/suitability gates (blur, resolution, lighting, framing) and unifying `validate_and_normalize_garment_image` across Initial Scan & Hairstyle routes.
   - **M3-3 (Synthetic Robustness Harness):** Adversarial synthetic robustness fixtures (blur, crop, lighting shifts, occlusion) for MediaPipe & VLM contract testing.
   - **M3-4 (Calibrated Skin Reference Tooling):** Reference schema & lighting-check validation tooling (populated only when owner supplies approved reference).

---

## 6. WP-M3-1b Update — Shared Image Validation, Suitability Readiness & Synthetic Baseline

- **Shared Validation & Preprocessing (`image_validation.py`):** Unified `validate_and_normalize_image` and `validate_and_normalize_upload` across `CreateOutfitRun`, `EphemeralOutfitAnalysis`, `CreateHairstyleImageRun`, `EphemeralHairstyleAnalysis`, `CreateBodyAppearanceRun`, and `garment_extraction.validate_and_normalize_garment_image`; updated `MediaPipeFaceLandmarkerAdapter.decode_rgb_image` to apply EXIF orientation (`ImageOps.exif_transpose`), `MAX_INPUT_PIXELS` (12MP), `MAX_INPUT_EDGE` (4096px), and decompression-bomb safety without cropping or appearance-altering filters.
- **Domain Suitability Readiness (`image_suitability.py`):** Added pure-domain suitability evaluators for `face`, `hair`, `beard`, `skin`, and `body` with explicit `is_experimental=True`, `approved=False`, `production_enforcement_enabled=False` flags on uncalibrated thresholds.
- **Skin-Reference Validation Tooling (`skin_body_observations.py`):** Added `validate_skin_reference` checking `w00–w05`/`c00–c05` coverage, empty/duplicate descriptions, unsupported keys, and calibration provenance (`is_calibrated=False` for text-only references; `FANSIVIBE_VISION_SKIN_REFERENCE={}` remains fail-closed).
- **EXT-07 Harness (`ext07-eval-harness-v1.1.0`):** Added `preprocessing_version`, `transformation_provenance`, `suitability_rejection`, `evidence_separation` (`contains_representative_human_evidence`), and `proposed_thresholds_approved`.
- **Synthetic Live-Model Baseline (`qwen3-vl:4b-instruct`, isolated evaluation candidate):** 3/3 repeatability on `F01_base`, `F02_base`, `B01_base`; `R04_exif_orientation` transposed `640×512 → 512×640`; `R11_blank_frame` abstained (`no_face_detected`) on both VLM and MediaPipe; `R12_multiple_faces` abstained (`ambiguous_subject`) on MediaPipe while `qwen3-vl:4b-instruct` emitted `round`; `hair_beard` and `skin_body` remained non-emitted on procedural Pillow drawings.

---

## 7. WP-M3-2 Update — Hair and Beard Intelligence, Prompt Reliability & Suitability Readiness

- **Non-Emission Root Cause:** Live inspection of `qwen3-vl:4b-instruct` (`ee4b975b58c1`, Q4_K_M) showed that under `appearance-prompt-v1`, the model either omitted `hair_beard` (`F01_base`, `R05_crop_lower_face`, `R06_lower_face_occlusion`) or emitted flat scalar values (`"hair_type": "straight"`, `"beard_present": true`) on `F02_base` and `R12_multiple_faces` instead of `{"value": ..., "visibility": "clear"}`, which `HairBeardObservations.parse` rejected.
- **Prompt & Contract Improvements:** Added versioned prompts (`appearance-prompt-v2-clarified`, `hair-beard-focused-v1`, `hair-beard-assessability-v1`), explicit nested JSON examples in `prompt_rules()`, optional `prompt_version` tracking in `HairBeardObservations` / `project_observations`, and `analyze_hair_beard_candidate` for isolated evaluation.
- **Hair & Beard Suitability & Subject Ownership (`image_suitability.py`):** Extended `assess_hair_suitability` (multi-subject, lighting, motion blur, experimental low-res, partial-framing/extension per-attribute assessability), extended `assess_beard_suitability` (lower-face crop, face covering, hand/object occlusion, lighting, explicit `beard_presence_state`), and added `assess_subject_association` to flag multi-subject images (`mediapipe_face_count > 1`) even when the VLM emits a single face/hair/beard prediction.
- **EXT-07 Diagnostics (`appearance_extraction_eval.py`):** Added `suitability_diagnostics` on `AppearanceRunResult` and `suitability_diagnostics_summary` in `evaluate_appearance_runs`.
- **Synthetic Comparison (`qwen3-vl:4b-instruct`):** `appearance-prompt-v2-clarified` improved valid `hair_beard` emission from `0/9` (`appearance-prompt-v1`) to full 9-field emission on `F02_base`, 5 hair fields on `F01_base`, correct `beardPresent` omission on `R05_crop_lower_face` and `R06_lower_face_occlusion`, and abstention on `R02_low_res` and `R11_blank_frame`. Representative human accuracy (`APP-05`, `APP-06`, `EXT-07`) remains gated on consented human fixtures and multi-reviewer labels.

---

## 8. WP-M3-3 Update — Skin and Body Intelligence, Prompt Boundary & Ambiguous-Subject Safety

- **Production Prompt Boundary Reconciled:** Restored `OllamaVisionAppearanceAdapter.__init__` defaults to `prompt_variant="legacy"` (`appearance-prompt-v1`) and `body_prompt_variant="legacy"` (`body-prompt-v1`), keeping `appearance-prompt-v2-clarified` and `body-prompt-v2-clarified` isolated for explicit evaluation selection.
- **Ambiguous-Subject Enforcement:** Wired `_verify_single_subject` (MediaPipe `ambiguous_subject` guard; zero-face `no_face_detected` does not block hair/body) across `CreateOutfitRun`, `CreateHairstyleImageRun`, `CreateBodyAppearanceRun`, `EphemeralOutfitAnalysis`, `EphemeralHairstyleAnalysis`, `FacialProfileService`, and `apply_hair_beard_review` / `apply_skin_body_review`.
- **Body Non-Emission Root Cause (`qwen3-vl:4b-instruct` on `B01_base`):** Combined `analyze(capture_scope="full_body")` failed with `no_face_detected` on `B01_base` (no facial detail), while dedicated `analyze_body()` under `body-prompt-v1` emitted `skin_body` as a list or flat dict (`0/8` valid parses). Isolated `body-prompt-v2-clarified` achieved `3/3` repeatability on `B01_base` (`bodyType="average"`, `bodyShape="rectangle"`) and abstained on blank/multi-subject frames, but still emitted on cropped/occluded/blurred/low-res/underexposed synthetic variants, confirming it must remain isolated pending independent suitability gating and representative human calibration.
- **Skin & Body Contracts & EXT-07:** Extended `SkinReferenceValidationResult` (`is_owner_approved`, `is_production_authorized`), `assess_skin_suitability`, `assess_body_suitability` (per-attribute `bodyType` vs `bodyShape`), and `appearance_extraction_eval.py` (`skin_reference_calibrated`, `per_attribute_emission`, `unsupported_attribute_count`, `subject_association_counts`). Representative human evaluation (`APP-05`, `APP-06`, `APP-08`) and calibrated skin-tone reference remain gated.
