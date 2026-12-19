# FRA-02C.5 — Appearance Evidence and Face-Roll Quality Integrity

12 December 2026 · QC-04 · [DEC-047](../../DECISIONS.md#dec-047--face-roll-evidence-policy-qc-04) · [Quality contract review](FRA-02C_QUALITY_CONTRACT_REVIEW.md#qc-04--face-roll-quality-and-evidence-eligibility)

## Root cause and policy

The old 45° assertion called the adapter and interpreter in their default mode while expecting opt-in roll rejection. The baseline reproduced **15 passes and one failure**. The failing adapter label was `geometry_eligible`, rather than the test's `geometry_rejected`. Two independent handoff issues compounded the ambiguity. The quality attachment looked for raw measurements on a shared profile DTO and attempted to read a pose field from a redacted and potentially merged response. The suitability service would then recognize adapter labels but miss interpreter labels. Mounted testing also exposed a pre-existing skin-reference call without its required argument and a photo-only quality call in guest manual grooming, which receives no photo.

## Lifecycle and field inventory

| Stage and field | Authority, units and missing behavior | Downstream use |
|---|---|---|
| Input and `genericImageValid` | Upload validation and decoding verify format, byte and pixel bounds, normalize orientation and remove metadata. A valid image is not a face detection. The run reports the accepted input explicitly. | Typed validation and subject checks precede downstream observations. Multiple faces still block person-specific processing on the existing boundary. |
| Face count and landmark dimensions | MediaPipe reports zero, one, or ambiguous multiple faces, or detector unavailable. Internal landmarks carry normalized coordinates. Distances are image-space pixels and ratios are unitless. Invalid or insufficient data cannot support geometry. | The quality handoff reads current-image evidence from the capture probe. It cannot use a saved measurement as evidence about this capture. |
| Yaw, pitch and roll | The adapter validates a finite 4×4 transform and near-orthonormal rotation before extracting signed Euler degrees. Rotation arctangent gives angles within ±180° and pitch within ±90°. A missing/nonfinite angle stays null. | Internal diagnostics retain angles. The public facial-landmarks view carries redacted pose status, direction, and optional action, with no raw numeric angles. |
| Geometry suitability | Interpreter status maps to eligible, limited or rejected geometry. Missing pose remains unknown. Default roll is diagnostic for the pose gate. | Current visibility, image quality and per-subject evidence still constrain use. Geometry eligibility does not establish universal attribute usability. |
| Face proportions, width/length, cheek/jaw, symmetry and visible forehead | The interpreter emits individual observations or insufficient evidence with a null value. Distances and classifications remain image-space proxies with existing experimental tags and limitations. Symmetry continues to require visible bilateral pairs and its existing pose support guard. The proxy guard was already in force and is separate from the experimental roll gate. | In the synthetic high-roll default case, valid proportions remain provisional and symmetry is unavailable. Missing pose and inadequate landmark geometry withhold geometry. The existing forehead/hairline and regional visibility boundaries remain independent. |
| Face shape and hair/beard | Existing VLM face-shape observation or separately identified manual/confirmed input, plus hair/beard region-specific model observations. Missing beard evidence does not imply absence. | Explicit unassessability blocks a claimed observation from receiving a reviewable disposition. Independent visible observations and the manual grooming path remain supported. |
| `attributeAssessability`, `observationDispositions`, `observationUncertainty` | Current run combines subject-specific eligibility and available observation. Missing or explicitly unassessable observations do not receive a value or inflated confidence in this metadata. Existing heuristic geometry values remain with their source evidence and are not copied into model-reported or calibrated probability fields. | Additive result metadata describes the current capture and supports honest review or abstention. It grants no User Model authority or FFO eligibility. |
| `recaptureGuidance`, `facialProfileAssessment` | Reason-based optional advice and manual options are separate from the saved profile's journey-specific completeness assessment. A default diagnostic roll alone does not create face retake guidance. | Existing hairstyle profile reuse requires fresh face shape plus core geometry. Beard and grooming reuse their narrower face-shape contract and can accept supported manual inputs. Neither generic photo acceptance nor a partial confidence label increases ranking eligibility. |

The existing opt-in roll bands are 15° and 30°. The interpreter now names the limited roll band separately from the yaw threshold. Both entry points still default to non-enforcement. The pre-existing symmetry proxy limitation remains applied to symmetry only. No default numeric gate was added.

## Observed behavior and implementation

| Synthetic geometry | Default | Explicit experimental opt-in |
|---|---|---|
| 0° | Eligible geometry. Proportions and approximate symmetry estimated with independent evidence. | Same result. |
| 20° | Eligible geometry. Provisional proportions remain available. Symmetry withheld, with null value and confidence. | Limited geometry. Proportions and symmetry withheld. |
| +45° / −45° | Eligible geometry. Signed roll remains diagnostic. Provisional proportions can be available and symmetry is withheld. No roll-only retake. | Geometry rejected for frontal measurements, with a frontal photograph action when frontal geometry is required. Proportions and symmetry withheld. |
| Missing pose | Unknown pose with no invented 0° or automatic retake. Geometry abstains and valid landmark-count evidence remains distinguishable. | Missing data stays unknown. |
| Insufficient landmarks or invalid transform | Geometry abstains or the adapter rejects invalid measurements. Independent model evidence is still subject to its own region and single-subject checks. | Same protections. |

A mounted guest upload used valid synthetic image bytes, a synthetic current-image MediaPipe profile at −45° and a stubbed appearance model. The actual API returned 200 and accepted the image. It reported geometry eligible, proportions as an experimental proxy, symmetry unassessable and insufficient, no calibrated probability and no retake guidance. The independent face-shape value was preserved. The guest fixture's DB tripwire verifies that no DB dependency is used.

Flutter reads explicit per-subject limitation metadata. Hairstyle and grooming display a limited-photo statement with existing manual options. Hairstyle suppresses the existing confidence badge when the current photo has explicit limitations. Old snapshots without the fields retain their presentation. No navigation, profile-edit workflow, match formula or recommendation ranking changed.

User Model merge, correction, clear, evidence history and ownership rules remain in their existing services. Scoped regression tests cover protected confirmations, reprocessing after clear, provenance, stale evidence, guest isolation, cross-account access, and fresh versus incomplete geometry. Hairstyle, beard and grooming consumers retain their separate input and decision contracts. QC-04 does not enable cross-module consumption or FFO publication.

## Verification commands and results

Baseline from `backend/`: `FANSIVIBE_DISABLE_DOTENV=1 PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_wp_m3_4_face_intelligence.py tests/test_wp_m3_5_cross_domain_quality.py`. Final selection from the repository root:

```sh
/tmp/qc04-backend-run backend/tests/test_wp_m3_4_face_intelligence.py backend/tests/test_wp_m3_5_cross_domain_quality.py backend/tests/test_wp_m3_2_hair_beard_intelligence.py backend/tests/test_ephemeral_analysis.py backend/tests/test_hairstyle_image_router.py backend/tests/test_shared_facial_intelligence.py backend/tests/test_attribute_actions.py backend/tests/test_current_hair_beard.py backend/tests/test_grooming_api.py backend/tests/test_grooming_consumer.py backend/tests/test_hairstyle_consumer.py backend/tests/test_appearance_evaluation.py backend/tests/test_ffo_eligible_decision.py backend/tests/test_qc01_occasion_explanation.py backend/tests/test_fra02b_customer_journey.py backend/tests/test_discovery_api.py backend/tests/test_complete_looks.py backend/tests/test_multi_retailer_offers.py -k 'not migration and not downgrade'
```

**340 passed**, two migration-related tests deselected. The wrapper ran `pytest -q --tb=short -ra -p no:cacheprovider --basetemp=/tmp/qc03-pytest`; model doubles work with vision enabled and a deliberately unreachable loopback vision endpoint, dotenv disabled, and no configured live MediaPipe model inside the suite. The existing protected credential was read in process. TCP restricted role and application-engine target passed `tests/db_safety.py` checks. Revision remained **0042** and **all 38 public table counts matched**, including zero synthetic user, analysis, observation and wardrobe rows after cleanup. No migration definition nor historical record was rewritten.

From the Flutter app root:

```sh
/tmp/qc03-flutter test --no-pub --reporter expanded test/hairstyle_result_screen_test.dart test/hairstyle_models_test.dart test/hairstyle_scan_screen_test.dart test/hairstyle_service_test.dart test/grooming_result_screen_test.dart test/grooming_input_screen_test.dart test/current_appearance_editor_test.dart test/outfit_occasion_explanation_test.dart test/outfit_score_test.dart test/discover_unified_api_test.dart test/discovery_edit_test.dart
dart --suppress-analytics analyze lib/shared/appearance lib/features/hairstyle/data/hairstyle_mock_data.dart lib/features/hairstyle/presentation/hairstyle_result_screen.dart lib/features/grooming/data/grooming_models.dart lib/features/grooming/presentation/grooming_result_screen.dart test/hairstyle_result_screen_test.dart test/grooming_result_screen_test.dart
/tmp/qc03-flutter build web --no-pub --no-web-resources-cdn --dart-define=ASSISTANT_BASE_URL=http://127.0.0.1:18264 --output=/tmp/qc04-web
```

**122 passed**, scoped Dart analysis clean and Flutter web built. The outcome includes QC-01 occasion evidence, QC-02 score semantics and QC-03 Discovery DTO/budget regressions. No full-project count is implied.

## Browser and model verification


The real Flutter build ran in headless Brave over loopback. A guest-entry attempt reached the actual **Face Scan** route with a repository-generated image and synthetic camera. The browser did not complete consent and submission, did not send the appearance-analysis request, and did not show the result advisory. A later retry ended at the entry route. The mounted API and widget results above are separate evidence. Browser host command:

```sh
FANSIVIBE_DISABLE_DOTENV=1 FANSIVIBE_DISABLE_VISION=true FANSIVIBE_CORS_ORIGINS='["http://127.0.0.1:18265"]' PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=backend backend/.venv/bin/python /tmp/qc04-browser-host.py
```

The installed MediaPipe Face Landmarker ran on CPU in a separate bounded probe. The probe called `extract_raw_measurements` and `interpret` with the existing procedural face image and its ±45° rotations, using the existing local model asset. It measured rolls **−0.07°, +45.15°, and −45.48°**, respectively. All three were classified as eligible in default mode. The provisional proportions estimate remained available. Symmetry was estimated on the frontal drawing and insufficient on the two rotated drawings. This was live MediaPipe with synthetic pixels. The vision model was stubbed for the mounted and browser probes. No live Ollama inference or representative photographic accuracy was demonstrated.

## Representative dataset and future calibration

The repository's EXT-07 documents identify synthetic robustness drawings and exclude the existing local JPEG collection while consent and provenance are unresolved. No authorized representative dataset with independently reviewed output, subject variation, pose, lighting and camera coverage was found. No personal image was accessed or collected. [EXT-07 evaluation foundation](MODULE3_WP_M3_1_EVALUATION_FOUNDATION.md)

Future validation needs separate authorization. Verify consent and permissible uses before viewing candidate captures. Define each target attribute and its acceptable abstention criteria, with independent reviewers, disagreement tracking, and an anatomical reference where the claim requires one. Split by person and device before tuning. Compare default and opt-in policies across paired frontal, positive and negative roll, yaw/pitch overlap, crop, occlusion, lighting, expression and camera variation. Report assessability, coverage, false acceptance, false abstention and retake burden by attribute and relevant appearance strata. Validate uncertainty against held-out labels and review impact on protection of reported or confirmed attributes. Require an explicit release decision before changing default thresholds. This plan was not executed.

## Files, completion and handoff

- Backend implementation: `backend/app/application/analysis.py`, `backend/app/domain/facial_interpretation.py`, `backend/app/domain/services/image_suitability.py`.
- Flutter implementation: `lib/shared/appearance/photo_evidence.dart`, hairstyle and grooming result models, and their result screens.
- Tests: `backend/tests/test_wp_m3_4_face_intelligence.py`, `backend/tests/test_ephemeral_analysis.py`, `test/hairstyle_result_screen_test.dart`, `test/grooming_result_screen_test.dart`.
- Documentation: this report, CURRENT_STATE.md, DEC-047. Skills used: audit-verify-explain-grade-5 and flutter-add-widget-test.

QC-04 implementation and scoped automated verification are complete. A browser-driven photo submission/result and representative validation remain open. FRA-02C.6 requires separate authorization.
