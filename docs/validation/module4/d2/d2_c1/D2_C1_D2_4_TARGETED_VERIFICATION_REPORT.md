# D2.C1 — D2.4 Targeted Verification and Authorization Report

**Scope:** Read-only verification of `backend/app/domain/services/grooming_evaluation.py`, `backend/app/domain/services/knowledge_resolver.py`, `backend/tests/test_grooming_evaluation.py`, and D2.4 documentation (`docs/validation/module4/d2/d2_4/`).

---

## 1. D2.4 Grooming Behavior Verification

| Requirement | Verified Behavior | Code / Test Evidence |
|---|---|---|
| Beard presence tri-state | `True` preserves 7 `BEARD_DETAILS`; `False` clears all 7 atomically (`status="cleared"`, `normalized_value=None`); `None` preserves `status="missing"` without defaulting to `False`. | `grooming_evaluation.py:273-306`; `test_grooming_evaluation.py:148-205` |
| Seven-field atomic clearing | `beard_present=False` sets `beard_details_cleared=True` and prevents stale legacy `BEARD_DETAILS` revival; never equates clean-shaven with inability to grow a beard. | `grooming_evaluation.py:274-277,303-306`; `test_grooming_evaluation.py:148-205` |
| Eligible saved-look boost | `evaluate_grooming_intelligence` forwards `saved_look_records` to D1.4B `evaluate_grooming_from_combined_input`, which applies E7C cutoff and `LearningControls` gating. | `grooming_evaluation.py:1580,1594`; `grooming_consumer.py:159-194,337` |
| Explicit preference behavior | `excluded_look_ids` -> `supported_incompatible`; `preferred_look_ids` -> `supported_compatible`; `structured_goals` -> `policy_blocked` (`POL-15`); otherwise `not_evaluated`. | `grooming_evaluation.py:1325-1373`; `test_grooming_evaluation.py:274-324` |
| General grooming journey | `journey="grooming"` sets the 6 beard-specific dimensions to `not_evaluated`, does not require beard attributes, and ignores `requested_beard_style`. | `grooming_evaluation.py:748-1324`; `D2_4_BEARD_PRESENCE_AND_GENERAL_GROOMING_REPORT.md` |
| General grooming non-beard evaluation | **Performs zero supported non-beard knowledge evaluation.** `_evaluate_general_grooming_applicability` fails closed (`APP-08` / `draft_not_eligible` / `ineligible_knowledge`) unless a `SyntheticGroomingConstraintSpec` is injected. Marking beard dimensions `not_evaluated` is **not** equivalent to evaluating non-beard grooming. | `grooming_evaluation.py:1376-1410` |
| Requested beard-style restrictions | `requested_beard_style` applies via `_BEARD_STYLE_LOOK_MAP` **only** when `journey == "beard"`; ignored in `journey == "grooming"`. | `grooming_evaluation.py:1347-1359` |
| Regional coverage unknown behavior | User Model lacks region-by-region beard observations; `coverage_and_connectedness_feasibility` returns `unknown` (`missing_personal_fields`) when regional checks are invoked without regional data. | `D2_4_BEARD_ATTRIBUTE_AND_EVIDENCE_COVERAGE.csv`; `test_grooming_evaluation.py:208-271` |
| Connectedness requirement behavior | No connectedness field in User Model; isolated synthetic connectedness checks return `unknown` / `supported_constraint` without inventing connectedness. | `grooming_evaluation.py:894-995` |
| Current vs future growth | Evaluates current `beard_density` / `beard_growth_direction` in synthetic mode only; never infers or fabricates future biological growth capability. | `grooming_evaluation.py:1118-1186` |
| Maintenance capacity & demand | Preserves `available_daily_minutes=0` without candidate demand as non-incompatible; real mode blocked under `POL-18`. | `grooming_evaluation.py:1268-1322` |
| Test-only eligibility restrictions | `TrustAnchor(..., test_only=True)` sets `test_only=True`, `customer_eligible=False`, `explanation_eligible=False`, `evaluation_mode="isolated_test_only"`, `authorization_scope="isolated_test_only_receipt"`. | `grooming_evaluation.py:1480-1516`; `test_grooming_evaluation.py:327-434` |

---

## 2. Confirmed Discrepancies & Task H / Task I Findings

1. **D2.4 Legacy Consumption Matrix Omission (Confirmed Documentation Discrepancy — Task I):**
   - `D2_4_ACTUAL_INFORMATION_AND_KNOWLEDGE_CONSUMPTION_MATRIX.csv` omits `history_learning.saved_look_ids` / `saved_looks` (as well as `skin_tone`, `body_type`, `style_type` consumed by `grooming_rules` via D1.4B).
   - Actual code (`grooming_evaluation.py:1580,1594` -> `grooming_consumer.py:159-194,337`) **does** consume permitted `saved_looks` under E7C `LearningControls`, matching D1.4B parity.
2. **Mixed-Eligibility FFO Verification (Reporting Omission + Missing Explicit Test, Not a Code Defect — Task H):**
   - `D2_4_KNOWLEDGE_ELIGIBILITY_AND_EVALUATION_CLASSIFICATION_REPORT.md` states *"Mixed-result evaluations preserve per-item eligibility without widening"* without citing an explicit mixed-FFO test case (**reporting omission**).
   - `test_grooming_evaluation.py:327` (`test_authorization_classification_mixed_result_and_parity`) tests `catalog_code="full_beard"` + `rule-grooming-facial-visual-effects` under a test-only receipt, rather than an FFO pair combining one `eligible=True` item and one `eligible=False` (draft) FFO item (**missing explicit mixed-FFO test**).
   - Code inspection (`grooming_evaluation.py:1502-1506,1517-1526`) confirms fail-closed behavior (`all(item.eligibility.eligible for item in ffo_items)`), so there is **no** authorization-widening defect.

---

## 3. Executed Test Verification (This Checkpoint)

- `backend/.venv/bin/pytest backend/tests/test_grooming_evaluation.py backend/tests/test_hairstyle_evaluation.py backend/tests/test_face_evaluation.py backend/tests/test_knowledge_resolver.py backend/tests/test_appearance_evaluation.py -q`: **33 passed, 0 failed, 0 skipped** in 25.79s.
- `backend/.venv/bin/pytest backend/tests/test_corpus_digest.py -q`: **7 passed, 0 failed, 0 skipped** in 2.34s.
