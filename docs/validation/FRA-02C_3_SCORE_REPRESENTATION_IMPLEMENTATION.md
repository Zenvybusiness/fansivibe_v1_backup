# FRA-02C.3 · Score representation integrity

12 December 2026 · QC-02 implemented and verified

## Policy and root cause

[DEC-045](../../DECISIONS.md#dec-045--score-representation-qc-02) and the [QC-02 quality review](FRA-02C_QUALITY_CONTRACT_REVIEW.md#qc-02--score-representation-and-formatting) authorize representing compatibility and raw contributions in their actual units. Compose had multiplied raw factor points by 100 in both backend wording and Flutter rows. Five points appeared as 500%. Total scores used a normalized scale but were labeled as percentage matches. Legacy Saved Looks also guessed units from magnitude or substituted zero for missing values.

QC-01 occasion evidence and its trust boundaries remain in place. Module 2 source-specific evidence confidence stays separate from compatibility, and absent confidence remains unknown. Module 3 knowledge eligibility stays separate from scoring. The Module 4 ranking/score contracts remain unchanged and internal. [Decision architecture](../backend/DECISION_ENGINE_ARCHITECTURE.md) · [Evidence governance](../../DECISIONS.md#dec-043--module-2-product-governance-policies-pol-01pol-06-pol-20) · [QC-01 implementation](FRA-02C_2_EXPLANATION_INTEGRITY_IMPLEMENTATION.md)

## Score inventory and implementation

| Field | Producer and units | Availability, persistence and presentation |
| --- | --- | --- |
| Candidate `score`; additive `scoreSemantics.rankingPoints` | Existing scorer's rounded, bounded raw ranking total, 0–100 points. Candidate ordering continues to use the raw total and the original tie-breakers. | Generate/Compose/Swap return the actual raw value in versioned metadata, and eligible new snapshots preserve it. It is a rule-based total rather than calibrated confidence. |
| `matchScore` | Existing `round(raw / 100, 4)` in Generate and Compose; Swap's nested outfit uses the same mapper. Number in 0–1. | Numeric compatibility contract preserved for old callers. New metadata identifies `outfit_builder_rules`, `rule_based_compatibility`, `normalized_0_1`, and component `points`. Flutter displays compatibility out of 100 and rounds nonnegative half-points upward only for presentation. No value is rounded again for ranking or persistence. |
| `compatibilityScore` and `previousCompatibilityScore` | Swap aliases the current normalized outfit score. The optional previous value is the existing previous-outfit estimate with request-only inputs and can lack owner/behavioral terms used in the new score. | The current value uses the nested score semantics. Missing previous values stay unavailable. The UI labels the earlier value as an estimate, with no claimed improvement or like-for-like percentage change. The guest-only local replacement does not carry forward the stale score. |
| `scoreBreakdown.totalScore` | Same existing normalized Compose total. | Compatibility summary only. No independent sum reconstructs the total. |
| `occasionMatch`, `paletteMatch`, `fitMatch`, `preferenceBonus`, `feedbackBonus`, `wearAdjustment` inside `scoreBreakdown` | Actual selected scorer contributions, in signed points. Occasion, palette and fit each 0–5, request-selected item preference 0–15, feedback −6 to +6 and wear 0–2. Other terms and bounds apply to the aggregate. | Numeric fields remain unchanged. Flutter displays signed points, retains true zero and does not manufacture absent contributions. Unsupported metadata suppresses the score and breakdown. Legacy component rows with no calculation may still show the raw values from the known route contract. |
| `styleScoreImpact` and `calculation` | Existing string fields, changed to units-safe copy. | Required string keys remain compatible. Flutter supplies the approved score label and no longer repeats legacy backend percentage prose. No score is generated from the prose. |
| Evidence confidence | No authoritative calibrated confidence in this Outfit Builder score path. | No new confidence datum or probability label. QC-01's legacy rule, source attribution and uncertainty remain separate. Optional model output still cannot control numeric or explanatory evidence. |

[Scorer](../../backend/app/domain/services/analysis_rules.py#L1698) · [Mapper and Compose](../../backend/app/application/outfits.py) · [Wire schema](../../backend/app/api/schemas/outfits.py) · [Flutter score decoder](../../newproject/flutter_application_1/lib/shared/outfit_score/outfit_score.dart)

Flutter accepts the documented normalized scale for legacy **live** DTOs without metadata. Unsupported version/source/unit, nonfinite and out-of-range values, and inconsistency between declared raw points and the normalized score are treated as unavailable. A legitimate zero renders as `0/100`. A missing score renders a neutral unavailable state. The candidate tabs, recommendation, swap badge and contributions retain their existing layouts. The shared ring's existing display for Event Details is unchanged.

### Saved Looks

New Generate, Compose and Swap snapshots preserve the normalized score, raw-score metadata and occasion evidence alongside canonical garment IDs. The save service's ownership, idempotency and source discrimination are unchanged. The app labels the result “Saved compatibility” and does not recalculate it. The persisted payload remains unverified historical client content and does not feed the scorer. Legacy Builder snapshots with recognizable Builder request and component fields use their documented normalized scale. Legacy `daily` records use their documented native 0–100 contract. Other unversioned shapes or unsupported metadata omit the badge. Historical records are never rewritten. The guarded journey verified metadata, score and QC-01 evidence through a fresh-session read and also verified an unmodified legacy snapshot without the additive metadata.

## Before and after

| Surface | Before | After |
| --- | --- | --- |
| Office contributes five points to a Travel-requested alternative | “Occasion alignment (500%)” | “+5 points”, with Travel and the contributing saved Office preference still distinct |
| Negative feedback contribution | Could show a double sign or unsupported percentage | Signed points such as “−4 points” (the UI uses a standard minus sign) |
| Composition total `0.41` | “41% match” | “Compatibility 41/100” |
| Saved four-piece outfit `0.43` | “43%” or source-dependent scale guessing | “Saved compatibility 43/100” from the persisted Builder contract |

The guarded before/after replay used the same synthetic outfit inventory and Travel request, separately for Office, Date and cleared preferences. In each branch the winner was T2+B2+O1+F1 at **0.43** across both runs. Ordered rows matched exactly on normalized totals, membership sizes and all numeric breakdown fields. Each branch returned ten candidates. The Office scores were four 0.43, four 0.41 and two 0.39. Date returned four 0.43, four 0.39 and two 0.36. Clear returned four 0.43, four 0.36 and two 0.34. Raw top score 43 and Swap score 0.43 agreed with the preceding scale. QC-01 evidence matched on every ordered row. Separate runs allocate new UUIDs; equal score groups were compared without assuming stable tie ordering across fresh databases. The same-run assertions verify Generate/Compose/Swap, owner isolation and canonical saved membership. [Guarded journey](../../backend/tests/test_fra02b_customer_journey.py)

## Verification

Protected runner credentials stayed in the task environment. The wrappers call the existing live TCP and application-engine guard before and after pytest and use the authorized disposable PostgreSQL fixture. Installed revision 0042 and all **38 public table counts** matched after the baseline, full suite, final regression and browser probe. Scoped synthetic tables returned to zero.

From the repository root:

```bash
bash /tmp/qc02-before.sh backend/tests/test_fra02b_customer_journey.py
bash /tmp/qc02-after.sh backend/tests/{test_fra02b_customer_journey,test_qc01_occasion_explanation,test_m13_outfits_api,test_m11_p3_wardrobe_to_outfit,test_p1_1_outfit_swap,test_outfit_generation_e2e,test_saved_looks,test_saved_looks_delete_api,test_p2s2_explainability,test_outfit_consumer,test_guest_ephemeral_adapters,test_explanation_intelligence,test_shared_decision_quality,test_recommendation_intelligence}.py
bash /tmp/qc02-final-backend.sh backend/tests/{test_fra02b_customer_journey,test_qc01_occasion_explanation,test_m13_outfits_api,test_p1_1_outfit_swap}.py
bash /tmp/qc02-browser-run.sh backend/tests/_qc02_browser_probe.py
```

The wrappers run `backend/.venv/bin/python -m pytest -q -s --tb=short -ra -p no:cacheprovider` with separate temporary base directories. They use the same context and credential controls as [FRA-02A](FRA-02A_POSTGRESQL_VERIFICATION.md). The temporary browser probe was removed after verification. Flutter commands from `newproject/flutter_application_1/`:

```bash
DART_SUPPRESS_ANALYTICS=true FLUTTER_SUPPRESS_ANALYTICS=true CI=true flutter --suppress-analytics test --no-pub --reporter expanded test/{outfit_builder_api,outfit_builder_screens,outfit_slot_swap,outfit_recommendation_reasons,outfit_generation_e2e,outfit_builder_occasion_transparency,saved_looks,saved_look_hydration,outfit_occasion_explanation,outfit_score}_test.dart
DART_SUPPRESS_ANALYTICS=true dart analyze lib/shared/outfit_score lib/shared/components/fansi_badge.dart lib/features/outfit_builder/data/outfit_models.dart lib/features/outfit_builder/presentation/outfit_recommendation_screen.dart lib/features/outfit_builder/presentation/widgets/{outfit_builder_widgets,outfit_slot_swap_sheet}.dart lib/features/profile/presentation/{saved_looks_screen,saved_look_details_screen}.dart test/outfit_score_test.dart
CI=true FLUTTER_SUPPRESS_ANALYTICS=true DART_SUPPRESS_ANALYTICS=true flutter --suppress-analytics build web --no-pub --no-web-resources-cdn --dart-define=ASSISTANT_BASE_URL=http://127.0.0.1:18262 --output=/tmp/qc02-web
```

| Run | Result |
| --- | --- |
| Guarded pre-change baseline | 1 passed |
| Guarded backend plus internal scoring and QC-01 regressions | 173 passed |
| Final guarded API rerun after presentation rounding | 66 passed |
| Final focused Flutter | 133 passed |
| Scoped Dart analysis | No errors or warnings. One existing informational redundant feedback import in Saved Looks, outside QC-02. |
| Flutter web build | Succeeded |
| Real loopback Brave | 1 probe passed. Signed in using the compiled Flutter UI, tried the Builder free-text and submit path, and then loaded the API-seeded saved look through real FastAPI. The detail API returned 200 and Flutter rendered “Saved compatibility 43/100”. The Builder interaction never submitted `/outfits/compose`, so live browser composition and browser-driven save/reload remain unverified. The Browser probe used the score presentation before the final wording/rounding cleanup, with the same observed 43/100 at this fixture value. |

There were no skips or failures in the listed final test selections. Updated assertions cover the approved change away from percentage labels, malformed score fields becoming unavailable while malformed required non-score data still fails decoding, and legacy saved values of unknown scale no longer displaying a badge. The first Flutter pass caught a narrow breakdown row layout and legacy wording assertions. The row now wraps and the revised assertions check the intended units.

## Files and readiness

Backend changes are limited to the Outfit Builder response schema/router and presentation mapping, the recommendation record's additive raw value, and focused API/journey assertions. No scoring-domain formula was changed. Flutter changes cover the shared score parser, optional score badge label, Builder DTOs, Recommendation and Swap widgets, Saved Looks list/detail, and focused tests. The implementation report, [CURRENT_STATE.md](../../CURRENT_STATE.md) and DEC-045 status were updated. Temporary browser files are outside the deliverable. Skills used: audit-verify-explain-grade-5 and dart-run-static-analysis.

QC-02 is complete within its authorization. Full browser-driven Builder save remains a verification gap. FRA-02C.4 is ready for separate authorization, and QC-03, QC-04, FRA-03 and Module 5 were not started.
