# D1.1 — Verification Report

**Date:** 2026-12-09
**Branch:** `module4-decision-engine`
**Base Commit:** `20b433cc23fe2ddf8e533a695e1e9e572cef11d9` (`checkpoint-d0-kp6`)
**Python Environment:** `backend/.venv` (Python 3.12.3, pytest 9.1.1; no dependencies installed)

---

## 1. Test Runs Executed (After Final Code Edit)

| Suite | Command | Passed | Failed | Skipped | Scope / Notes |
|---|---|---|---|---|---|
| D1.1 Unit & Compatibility Tests | `backend/.venv/bin/pytest backend/tests/test_decision_context.py -v` | 14 | 0 | 0 | Synthetic unit tests + legacy hairstyle/grooming adapter compatibility |
| Existing Regression Suites | `backend/.venv/bin/pytest backend/tests/test_analysis_rules.py backend/tests/test_grooming_engine.py backend/tests/test_e6c_shared_context.py backend/tests/test_style_preferences.py backend/tests/test_h44_recommendation_context_parity.py backend/tests/test_corpus_digest.py backend/tests/test_ffo_corpus.py -q` | 208 | 0 | 0 | Existing hairstyle, grooming, E6C context, style preferences, parity, and FFO corpus/digest suites |

**Total non-overlapping tests verified:** 222 passed, 0 failed, 0 skipped.

---

## 2. Corpus & Production Safety Verification

- **Authoritative FFO Corpus:** 489 documents (66 published, 9 reviewed, 414 draft)
- **Published digest:** `88bbc3eaf39acd884c823d75912418d4fed3846ae1b9eb6054661c2bee3e8083` (verified matching)
- **Full digest:** `6836d8e7ac7ea78615930631030bc3f533e770b1a2afcc81993f45ec21fc9b98` (verified matching)
- **K8–K14 Guidance Gates:** All 7 gates `active=False` (`dormant_fail_closed`)
- **Attribute History:** `Settings().attribute_history_enabled == False`
- **Git hygiene:** `git diff --check` clean; no Flutter, schema, migration, or Module 3 corpus changes.

---

## 3. Environmental Limitations

- Tests use synthetic inputs and existing repository fixtures; live PostgreSQL/Ollama integration workflows were not executed in this unit/regression verification pass.
- Deferred capabilities (D1.2 precedence resolution, D1.3 knowledge retrieval, D2–D8 stages, and consumer migrations) are not implemented and not claimed as tested.
