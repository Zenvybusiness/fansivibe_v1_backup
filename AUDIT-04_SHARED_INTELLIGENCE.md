# AUDIT-04 — Shared Intelligence (M2–M5)

**Source Spec:** `docs/expected_product/D04_R1_INTELLIGENCE_ARCHITECTURE.md` (4 modules, 41 responsibilities, 8 quality gates `QG01`–`QG08`, 6 execution modes `I01`–`I06`, 3 learning cycles).

---

## 1. Module Coverage Summary

| Module | Responsibilities | Actual Codebase Anchors | Impl | Verif | Core Finding |
|---|---|---|---|---|---|
| **M2** Customer Understanding | 10 (`M2.01`–`M2.10`) | `personalization.py` (800 lines), `context_builder.py`, `behavioral_evidence.py`, `learning.py`, `learning_controls.py`, `attribute_history.py` | **PARTIAL** | **FAIL/BLOCKED** | Strong preference/context structures, **but** no outfit-wear consumer into `LearningService`/`UserModel`; `outfits.py` conflict breaks `test_dqr01_benchmark.py` |
| **M3** Fashion Intelligence | 9 (`M3.01`–`M3.09`) | `data/ffo/*`, `ffo_retrieval.py`, `ffo_reasoning.py`, `ffo_compatibility.py`, `knowledge_resolver.py`, `knowledge_gates.py` | **PARTIAL** | **PARTIAL** | Archive-only FFO corpus (1,002 docs, 23 domains), **but** overlay records remain draft/non-rankable; face FFO retrieval closed; no current trend observations |
| **M4** Decision Engine | 12 (`M4.01`–`M4.12`) | `decision_composition.py`, `outfit_compatibility.py`, `candidate_retrieval.py`, `outfits.py`, `explanation_intelligence.py` (640 lines), `grounded_explanations.py` | **INCORRECT (broken)** | **FAIL** | **Committed merge conflict in `backend/app/application/outfits.py:260-266,276-286`** breaks syntax + imports; incoming branch violates `disliked_colors` soft-preference contract with undefined `col` |
| **M5** Quality & Improvement | 10 (`M5.01`–`M5.10`) | `conclusion_admission.py`, `knowledge_gates.py`, `analysis_rules.py`, `test_dqr01_benchmark.py` | **PARTIAL** | **NOT VERIFIED** | **Zero occurrences** of explicit `QG01`–`QG08` / `QualityGate` pipeline in `backend/app/`; quality checks are fragmented per domain service |

**Total Intelligence Responsibilities Assessed:** **41 / 41** (`M2`: 10, `M3`: 9, `M4`: 12, `M5`: 10). None are independently verified live end-to-end on the current `main@06651918` commit because `outfits.py` fails to import.

---

## 2. Eight Quality Gates (`QG01`–`QG08`)

A codebase-wide grep (`QG0[1-8]|quality_gate|QualityGate`) across `backend/app/` returned **0 matches**.

| Gate | Expected | Actual Equivalent / Gap | Impl | Verif |
|---|---|---|---|---|
| `QG01` Input quality | Validate completeness & reliability of inputs | Ad-hoc Pydantic schemas & service guards | PARTIAL | NOT VERIFIED |
| `QG02` Knowledge quality | Enforce knowledge eligibility & provenance | `knowledge_gates.py`, `conclusion_admission.py`, archive digest verification | PARTIAL | PARTIAL |
| `QG03` Constraint validation | Hard constraints block invalid candidates | `analysis_rules.py`, `style_preferences.py`, `outfits.py` (**currently broken**) | **INCORRECT** | **FAIL** |
| `QG04` Suitability validation | Verify personal & context suitability | Scattered domain `*_evaluation.py` services | PARTIAL | NOT VERIFIED |
| `QG05` Consistency evaluation | Cross-domain coherence & conflict detection | `combined_appearance_evaluation.py` | PARTIAL | NOT VERIFIED |
| `QG06` Explanation validation | Grounded explanations without hallucinated claims | `explanation_intelligence.py`, `grounded_explanations.py` | PARTIAL | NOT VERIFIED |
| `QG07` Output completeness | Verify complete response & limitations | Per-router response schemas | PARTIAL | NOT VERIFIED |
| `QG08` Uncertainty evaluation | Surface uncertainty & no-valid-solution states | Partial eligibility/fallback handling; no unified gate contract | PARTIAL | NOT VERIFIED |

---

## 3. Three Governed Improvement Cycles

| Cycle | Expected | Actual Implementation | Status |
|---|---|---|---|
| **1. Individual Customer Learning (M2)** | Reversible learning from eligible actual outcomes | `LearningSignals`, `FeedbackEvents`, `ActivityDays`, `learning_controls.py`. **Gap:** Saved-look outfit wear (`0049`) has **no supported consumer** in `LearningService` / `UserModel` (confirmed by `OUT-03R`). | **PARTIAL** |
| **2. Decision Improvement (M5/M4)** | Regression benchmarks & controlled rule updates | `test_dqr01_benchmark.py` (100 engineer-proposed scenarios), CI regression list (`11fd21ed`). **Currently blocked by `outfits.py` conflict.** | **PARTIAL / FAIL** |
| **3. Reviewed Knowledge Improvement (M5/M3/S06)** | Governed draft → review → approved promotion | Archive-only `dev_knowledge/` + `approval_receipts.py` + `protected_staging.py`. Active overlay records remain **draft / non-rankable** pending founder/steward authorization. | **PARTIAL** |

---

## 4. Key Intelligence Risks
1. **Committed merge conflict (`outfits.py`)** breaks `M4` and `S13/S14` import graph on `main`.
2. **Hard vs soft preference confusion** inside the `aeda80b9` side of the conflict (`disliked_colors` treated as hard exclusion despite docstring & POL-DQR-02).
3. **Draft knowledge boundary:** Overlay fashion/face/beard/trend knowledge cannot ethically or architecturally drive live customer rankings while marked draft/non-rankable.
4. **No unified `QG01`–`QG08` runtime gate orchestrator.**
