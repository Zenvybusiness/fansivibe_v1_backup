# FRA-02C.2 · Recommendation explanation integrity

12 December 2026 · QC-01 implemented and verified

## Policy and root cause

[DEC-044](../../DECISIONS.md#dec-044--recommendation-explanation-integrity-qc-01) records the approved occasion-explanation policy. DEC-045 through DEC-047 record product approval of QC-02, QC-03 and QC-04. Their implementation remains pending separate authorization.

Before QC-01, Generate and Swap repeated the requested occasion as “Matched for …” regardless of the actual category rule. Generate also attributed any positive result from the union to the selected occasion. Compose hard-coded similar prose in reasons and the saved snapshot, while Flutter's candidate conversion independently said “Matched for …”. In the retained FRA-02B scenario, Travel was the request and the four-piece winner had zero occasion points. Office could contribute on three-piece alternatives without thereby evaluating Travel as supported. [FRA-02B baseline](FRA-02B_CUSTOMER_JOURNEY_BASELINE.md) · [FRA-02C policy review](FRA-02C_QUALITY_CONTRACT_REVIEW.md)

## Backend contract

`analysis_rules._evaluate_outfit_occasion` computes the same existing set intersection and gives the same single five-point bonus when a common code exists. `score_outfit_candidate` uses those points and carries its immutable `OutfitOccasionEvaluation` forward on the candidate. Generate, Compose, and Swap map the captured result through `application.outfits._occasion_explanation`. The display layer does not run a second occasion evaluator. The existing request/preference union, eligibility, weights, normalized totals, tie-breaking and status codes are preserved. Compose uses captured raw points for the existing breakdown. The percentage-formatting issue in that breakdown is QC-02 and remains pending.

| Field under `occasionExplanation` | Meaning |
| --- | --- |
| `version` | Schema version `1` |
| `effectiveOccasion`, `occasionSource` | Temporary effective code and source `request`, `query`, or `default`; null source where the internal renderer cannot attribute the context |
| `confirmedPreferences`, `temporaryPreferences` | Persisted owner inputs and separately identified ephemeral preferences |
| `applicable`, `evaluated`, `disposition` | `positive_alignment`, `no_positive_support`, `unknown`, or `not_evaluated`; missing inputs can skip the rule and unsupported inputs can leave its result unknown |
| `contributions[]`, `rawPoints` | Actual matched codes with `request`, `confirmed_preference`, `temporary_preference`, `default`, or `unknown` source labels. Overlap is represented on the same code. Multiple codes or sources still share one bonus, not five points each. Raw points precede the overall score clamp. |
| `ruleId`, `provenance`, `limitations` | `legacy_category_occasion_v1`, `legacy_scoring_rule`, and category-only limits. The legacy rule has no contradiction decision or approved FFO attribution. Zero points do not establish conflict or objective unsuitability. |
| `summary` | Server-generated customer wording separating context from the contributing evidence |

No new knowledge is consulted. Guest inputs are labeled temporary so an ephemeral preference cannot appear as a persisted owner preference. The internal shared-session adapter keeps its existing numeric path and forwards context origin only when established. No customer route was connected to that session.

### Optional model enforcement

Compose keeps the deterministic rationale and gives the optional model the structured occasion evidence and a list of already-renderable styling tips. The adapter accepts only an exact 1-based selector and resolves it to the corresponding server-provided tip. Compose checks membership again before appending the selected tip. The model cannot write rationale text, occasion evidence, scores, rule IDs or knowledge claims. Tests covered unavailable model, no response, invalid index, unsupported or contradictory occasion prose, invented knowledge provenance, and a valid selection. The production model was not enabled and live model output was not tested. Existing unrelated uses of `enrich_stylist_recommendation` were left in place.

## Flutter and historical saves

The shared Dart decoder reads the versioned evidence and retains it through Compose candidate conversion and the Swap DTO. The existing occasion metric displays context and supported evidence in the same layout. Local guest-only swap previews drop prior occasion evidence when their membership changes and use a neutral fallback. Legacy recommendations suppress the known unsupported occasion-claim strings without suppressing other reasons.

New saves carry the original evidence with the selected item snapshot. Save still checks canonical component UUID ownership, source and idempotency using the existing boundary. Fresh-login retrieval retains the saved evidence and canonical UUIDs. Legacy records remain unchanged in storage and render a neutral occasion fallback. The Saved Looks UI labels structured snapshot explanation as **unverified**. Snapshot metadata is provided by the client and is preserved as historical display data. It is not accepted as evidence for ranking, new owner preferences, or governed knowledge. Cryptographic attestation or server-owned evaluation storage is outside this change. The fixture also persists and reopens a synthetic legacy snapshot to verify no backfill or rewrite.

## Before and after

| Scenario | Before | After | Numeric result |
| --- | --- | --- | --- |
| Travel requested, four-piece winner | “Matched for Travel across 4 categories.” | “Requested occasion: Travel. Occasion suitability was not established by the category rule.” | 0.43 winner and 0.0 occasion points before and after |
| Travel requested, Office preference supports three-piece alternative | Generic occasion reason could imply Travel was supported | “Requested occasion: Travel. Category rule supports Office (from your saved preferences).” | 0.41 and 5.0 raw occasion points before and after |
| Swap the selected top, preferences cleared | Unconditional Travel match | Same evidence as the equivalent scored membership and context in the zero-point example | 0.43 before and after |
| Fresh-session detail | Saved raw historical prose | Same saved versioned evidence, labeled historical and unverified in Flutter | Same score and canonical references within the verified save/reload |

For Office, Date and clear, the ordered Compose tuples of normalized score, garment count and raw occasion points matched exactly across the before/after runs. The returned count remained ten. The recorded winner had the same alias membership in all three states in both runs. The test verifies Generate/Compose/Swap evidence consistency on one real wardrobe within a run. Separate runs allocate new UUIDs, so order within equal-score and size groups remains governed by the existing UUID tie-break. Existing internal behavioral parity and explanation tests ran. No QC-02 formatting, Discover currency or face-roll change was made.

## Verification

Database commands used the protected FRA-02A URL. The temporary wrappers in the commands below set `FANSIVIBE_TEST_DATABASE_URL` from the existing owner-only file, disabled dotenv and external LLM/vision/reasoning, and ran the existing live guard plus application-engine check immediately before and after pytest. They used the normal fixture migration and cleanup against head 0042. No real credentials were passed on the command line.

```bash
# From backend/ before implementation
bash /tmp/fra02c2-before.sh tests/test_fra02b_customer_journey.py

# From the repository root after implementation
bash /tmp/fra02c2-root.sh \
  backend/tests/test_fra02b_customer_journey.py \
  backend/tests/test_qc01_occasion_explanation.py \
  backend/tests/test_m13_outfits_api.py \
  backend/tests/test_m11_p3_wardrobe_to_outfit.py \
  backend/tests/test_p1_1_outfit_swap.py \
  backend/tests/test_outfit_generation_e2e.py \
  backend/tests/test_saved_looks.py \
  backend/tests/test_saved_looks_delete_api.py \
  backend/tests/test_p2s2_explainability.py \
  backend/tests/test_outfit_consumer.py \
  backend/tests/test_guest_ephemeral_adapters.py \
  backend/tests/test_explanation_intelligence.py

# From the Flutter directory
DART_SUPPRESS_ANALYTICS=true FLUTTER_SUPPRESS_ANALYTICS=true CI=true \
  flutter --suppress-analytics test --no-pub --reporter expanded \
  test/{outfit_builder_api,outfit_builder_screens,outfit_slot_swap,outfit_recommendation_reasons,outfit_builder_occasion_transparency,saved_looks,saved_look_hydration,outfit_occasion_explanation}_test.dart
```

The wrappers use `-m pytest -q -s --tb=short -ra -p no:cacheprovider` and an isolated temporary base directory. Scoped `dart analyze` covered the shared explanation decoder, the Builder DTO, Recommendation, Swap, Saved Look Details and the new Flutter test. Web build command was `flutter --suppress-analytics build web --no-pub --no-web-resources-cdn --dart-define=ASSISTANT_BASE_URL=http://127.0.0.1:18262 --output=/tmp/fra02c2-web`.

| Check | Result |
| --- | --- |
| Pre-change mounted baseline | **1 passed**, no failures or skips |
| Final guarded backend suite | **160 passed**, no failures or skips |
| Focused Flutter tests | **121 passed**, no failures or skips |
| Scoped Dart analysis | No issues |
| Updated Flutter web build | Succeeded |
| Guarded browser smoke | **1 passed**. Headless Brave signed in through the Flutter UI against loopback FastAPI and retrieved the pre-seeded versioned saved look via its real detail endpoint (HTTP 200). Flutter rendered “Saved explanation (unverified): …”. The synthetic outfit was generated and saved through mounted API calls before browser sign-in. Browser-driven Builder composition, swap and save were not demonstrated. The temporary browser test was run as `bash /tmp/fra02c2-browser-run.sh backend/tests/_fra02c2_browser_probe.py` and removed after verification. |
| Database cleanup | Authenticated TCP guard and app engine passed again after the main suite and browser probe. Alembic remained 0042, all 38 public table counts matched, checked owner tables returned to empty, and zero other clients were observed during final checks. |

The initial backend run from `backend/` exposed a repository-root-only architecture test and the internal parity adapter's missing request attribution. Running from the root and forwarding verified explicit context resolved those failures. Tests that explicitly expected old request-as-match wording were updated under DEC-044. Numeric, owner and persistence assertions were retained and strengthened.

## Files and next phase

- Backend domain scorer and candidate, outfit service/consumer, wire schemas/router, optional model adapter, and focused explanation and mounted-journey regressions.
- Flutter shared decoder, Builder models, Recommendation and Swap presentation, Saved Look Details, and focused tests.
- [CURRENT_STATE.md](../../CURRENT_STATE.md), [DECISIONS.md](../../DECISIONS.md), and this report.

QC-01 is complete within its authorized scope. FRA-02C.3 has an implementation and regression baseline and requires separate execution authorization. FRA-03 and Module 5 were not started. The live optional model and the full browser Builder-to-save flow remain unverified. Skills applied: audit-verify-explain-grade-5 and dart-run-static-analysis.
