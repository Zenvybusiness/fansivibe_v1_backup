# FRA-03B — Controlled Intelligence Comparison

12 December 2026 · Arms A and B verified internally · Arm C blocked

## 1. Authorization and reproducibility

FRA-P01 through FRA-P06 are approved design policies under [DECISIONS.md](../../DECISIONS.md). FRA-03B separately authorizes the internal comparison. Neither authorizes customer routing, new scoring or precedence, schema changes, production knowledge use or UI implementation. [FRA-03A](../architecture/FRA-03A_CUSTOMER_SOLUTION_AND_DECISION_CONTRACT.md) · [Consolidated verification baseline](FRA-02C_6_CONSOLIDATED_QUALITY_VERIFICATION.md)

The [fixed comparison manifest](FRA-03B_COMPARISON_MANIFEST.json) records the protected baseline through Git/diff identity, harness and output hashes, fixed synthetic owners and garment UUIDs, available and missing fields, each request, budget, explicit clear and configuration. The checked-in [test-only replay](../../backend/tests/verification/test_fra03b_comparison.py) reproduces the detailed JSON at `/tmp/fra03b-results.json` or a path set via `FRA03B_RESULT`. The manifest is a fixed run record, separate from the mutable database fixture. Shared evaluation time and garment timestamps were fixed at 2026-12-12 00:00 UTC. Mounted requests use normal server time, with no weather, dated event, prior save, preference inference or wear/feedback input in the comparison. No clock or scorer was patched. The later A-only persistence probe is outside candidate comparison.

Canonical aliases: T1/T2 are navy/white cotton tops, B1/B2 black/beige cotton bottoms, O1 charcoal wool outerwear, F1 black footwear with unknown material. Fit, acquisition price and currency are unknown for all owned items. Foreign owner and top are independent synthetic rows. The incomplete-garment case additionally removes T1 material. Test input identity was fixed across replays, resolving V06-07 for this comparison.

## 2. Arm definitions and knowledge permission manifest

| Arm | Actual path | Evidence authorization |
|---|---|---|
| A | Real auth and mounted `POST /v1/outfits/generate`, `/compose` using guarded PostgreSQL and existing deterministic scorer. | Legacy operational source and rules. No shared session or new FFO authority. |
| B | `build_shared_decision_session` and `SharedDecisionSession.evaluate_outfit` exercise the legacy-backed D1.4C evaluator. `recommend_outfits_internal` exercises the D6 assembler and contextual findings. A separate `evaluate_contextual_fashion` call evaluates the exact memberships returned by mounted Compose. | No claim documents, no receipts, no test-only permission and no customer gate. Test-only overrides supply an empty evaluation index and strip bridge concept input from assembled wardrobe items. The adapter returns zero catalog records. Operational category/attribute values and hardcoded legacy/assembler rules remain. |
| C | **Blocked prior to execution.** | No applicable purpose-scoped offline authorization tied to this fixture, exact document and claim revisions, review/evidence records and verified resolver eligibility was established. Document IDs, claim IDs, receipts and eligible inputs admitted to this arm are empty. Proposed purpose: `decision_evaluation` under isolated comparison. Existing tests that exercise authorized fixtures under their own scopes do not transfer those permissions here. |

The source corpus matched digest `6836d8e7ac7ea78615930631030bc3f533e770b1a2afcc81993f45ec21fc9b98`. B uses the digest of the empty input for its controlled claim evaluation. Its D1.4C trace reported no knowledge consumed by the evaluator. The replay asserted all seven product gate providers inactive. No eligible claim was published, promoted or executed in C.

## 3. Scenario outcomes

A rankings are expressed in the existing normalized API scale with separately versioned signed point contributions. B legacy points and D6 assembler compatibility belong to their own paths. The D6 top value was 83.5 on its own scale. No score is compared numerically across arms.

| Customer scenario | A mounted Generate and Compose | B shared evaluation | C |
|---|---|---|---|
| Office using owned garments | Both 200. Ten Compose candidates. Winner T1/B1/O1/F1, normalized 0.43. Winner gets zero occasion points. Other actual common-code contributions report both request and confirmed preference. | D1.4C resolved Office; D6 ranked four, selecting T2/B1/O1/F1. Same-membership contextual evaluation reports unsupported occasion knowledge across ten. | Blocked |
| Travel using owned garments | Both 200, ten candidates, same 0.43 winner. Travel request supplies no positive evidence in this fixture. | Four ranked. Same-membership finding is unsupported knowledge, with no verified Travel suitability. | Blocked |
| Temporary Travel differs from saved Office | Both 200, ten candidates. Winner unchanged. Some alternatives get five Office points sourced only from confirmed preference. Different inputs do not themselves establish a conflict. | Resolved sequence Travel/Office preserved in D1.4C. D6 retains four and reports unsupported candidate occasion evidence. No precedence override. | Blocked |
| Missing essential bottom | Both 204 and empty. No fictional component. | D1.4C zero. D6 `no_feasible_combination`, no recommended partial outfit in this fixture. | Blocked |
| Incomplete garment attributes | Both 200. Ten choices including inputs with missing material. Casual winner T1/B1/O1/F1 at 0.48, five legacy points. | Four ranked. Matched evaluation flags `ambiguous_occasion` for Casual. It does not treat missing material as proof of a conflict. | Blocked |
| Temporary INR 350 cap | Both 200 using Office fields only. Mounted Builder has no cap field, so affordability is noncomparable. No price claim. | Four owner-only combinations pass the internal budget check with no purchase required. This proves neither a catalog price nor affordability for a different inventory. | Blocked |
| Incomplete personal information | Both 200. No personal state row at input and no appearance requirement. Casual winner and legacy points as above. | Four ranked, Casual ambiguity from existing resolver. No fabricated user data. | Blocked |
| Explicitly cleared Office preference | PATCH null 200. Both derive responses 200 with ten choices. Confirmed Office boost absent for Travel alternatives. | Travel remains, Office does not reappear, four ranked. Stored state unchanged by the requests. | Blocked |
| Foreign-owner reference | Mounted replacement attempt 404. All output memberships owned. | Foreign row injected at the input boundary raises `OwnerIsolationError`. Empty catalog cannot introduce another source. | Blocked |
| Identical requests | Fixed-ID Office Compose projection identical on repeat. | All eight scenario result projections repeat exactly within B. | Blocked |

### Assembly, evidence and uncertainty

For every nonempty scenario, mounted Compose returned 10 and the legacy-backed D1.4C layer ranked 12, including the 10 mounted memberships. D6 assembled four four-piece memberships. All four occurred inside the mounted result set. Thus the D6 alternative count and first position reflect a different assembly/ranking contract. Evaluating all 10 matching memberships directly through the existing shared evaluator retained the occasion disposition above. This separates the effect of enumeration from per-outfit findings. The internal evaluator provides candidate-linked reasons, per-dimension statuses and holdings. On this fixture the no-claim interpretation of Office/Travel is an explicit missing relationship. The Casual status comes from a hardcoded ambiguous-token branch in `data/ffo/occasion_practical_access.py::resolve_occasion`, projected as `conflicting_information` by `application/contextual_evaluation.py::_occasion_findings`. **Integration concern:** presenting this status as conflicting personal preferences would be misleading. Treat it as an intent/terminology mapping question. No scorer change or conflict-resolution UX was evaluated.

Verified difference: the internal path can surface budget scope and distinct evidence dispositions for an owned-only request even when the mounted Builder has no budget contract. It also distinguishes missing support from an empty inventory. Its four choices are narrower than the mounted ten here. This is an observed trade-off, not a wearability improvement or generalized regression. Human judgments about relevance, quality and preference satisfaction remain untested.

## 4. Invariants and operational parity

- **Passed in replay:** zero foreign/unowned items in all returned memberships, empty catalog in B, nonrestoration of explicit clear, unchanged current preferences/version during decision calls, deterministic membership projections, and no unauthorized FFO claim influence.
- **Passed/retained through mounted evidence and focused suites:** QC-01 attributes request, confirmed preference and actual contribution separately. QC-02 keeps normalized and point units distinct. The baseline shows no fabricated commercial price or calibrated confidence. QC-03/04 still apply to their respective surfaces, and were not generalized to Builder.
- **Concern, no production change:** shorthand Casual emits an internal conflict status with ambiguity provenance even on the full wardrobe. Unknown information must not be promoted to negative evidence. There was no case of missing garment detail alone causing a conflict. A future adapter must preserve the reason type or withhold the customer claim.
- **Persistence and history:** A-only mounted Candidates 200, Swap 200, Save 201, reopen under fresh login 200, with exact versioned score and explanation round trip. Subsequent score semantics matched the pre-save result. Existing owner hydration and untrusted historical display boundaries remain authoritative. No B or C trace was saved into customer records.

| Operation | A | B |
|---|---|---|
| Generate / Compose | Supported by mounted routes | Internal evaluation and independently assembled alternatives supported. Candidate cap/order, score units and exact outcome DTOs differ. |
| Candidate retrieval | Mounted owner-scoped slot API verified | Internal scoped retrieval and substitutions exist. No equivalent verified customer slot contract. |
| Swap and re-evaluation | Mounted Swap recomputes versioned evidence | Existing evaluator can assess a given membership. No shared user-action, validation or replacement API. |
| Save and fresh reopen | Mounted existing repository and app contract verified | No shared save or historical customer authority. Keep A operations authoritative. |

## 5. Safety and exact verification

Verified live TCP and application-engine scope through the existing protected-credential guard on `127.0.0.1:55432/fansivibe_test`, restricted role `fansivibe_test_user`, revision **0042**. All **38** public table counts matched before and after each completed guarded run. The harness reuses the existing fixture cleanup and replaces its migration setup with live guard verification of the already installed target. No migration ran in the comparison. Test JWT short-key warnings and Starlette TestClient deprecation appeared in the runner. No other database was used.

From repository root, the protected wrapper invokes `pytest -q --tb=short -ra -p no:cacheprovider` under the verified DSN. It disables dotenv and optional LLM/reasoning, using an unreachable loopback vision host and no model path. The file `/tmp/qc04-backend-run` is the prior wrapper calling `/tmp/qc03-guard.py`.

```sh
/tmp/qc04-backend-run backend/tests/verification/test_fra03b_comparison.py backend/tests/test_shared_decision_quality.py backend/tests/test_ffo_eligible_decision.py backend/tests/test_qc01_occasion_explanation.py backend/tests/test_wp_m3_4_face_intelligence.py backend/tests/test_complete_looks.py backend/tests/test_decision_context.py
/tmp/qc04-backend-run backend/tests/verification/test_fra03b_comparison.py
```

**112 passed** in the combined group. The extended operational parity rerun passed **1**, already represented by the comparison test in the combined group. An initial harness login assertion failed because the synthetic seed omitted its required UserState row. The isolated fixture was corrected. From the Flutter app root, using the cached Flutter wrapper:

```sh
/tmp/qc03-flutter test --no-pub --reporter expanded test/outfit_occasion_explanation_test.dart test/outfit_score_test.dart test/discover_unified_api_test.dart test/discovery_edit_test.dart test/hairstyle_result_screen_test.dart
```

**45 passed**. No browser, broad suite, live model or photographic validation ran in FRA-03B.

## 6. Remaining gaps and readiness

V06-01 browser Compose/Swap/save, Discovery budget and photo submission remain open. V06-02/03 legacy Flutter assertions, V06-04 invalid image fixtures and V06-05 the incomplete broad backend run remain untouched. V06-06 calibration and live Ollama remain outside scope. V06-07 fixed-ID replay is addressed for this comparison. Arm C requires a valid scoped permission and verified eligibility manifest. No authorized evidence was available to determine whether eligible FFO claims add customer value. See the [UI/UX capability mapping](../architecture/FRA-03B_UI_UX_CAPABILITY_MAPPING.md) for specific function and state boundaries.

**FRA-03C is conditionally ready for separately authorized blueprint and wireframe design**, using mounted evidence and clearly marked future states. Runtime integration remains unready pending an adapter decision, browser verification, evidence-admission scope and any further release authorization. FRA-03C has not begun.
