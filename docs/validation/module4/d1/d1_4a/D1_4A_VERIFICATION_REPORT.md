# D1.4A — Verification Report

## 1. Executed Test Suites

Environment: `backend/.venv/bin/pytest --basetemp=/tmp/fv_pytest` (no dependencies installed).

| Command / Scope | Passed | Failed | Skipped | Notes |
|---|---:|---:|---:|---|
| `backend/tests/test_hairstyle_consumer.py -v` | 16 | 0 | 0 | Covers D1.4A integration, parity, counterfactuals, knowledge boundaries, auth safety, corrections/clears, owner/guest/learning isolation, corpus & gate regression |
| Combined D1.1 + D1.2 + D1.3 + D1.4A + existing regressions (`test_decision_context.py`, `test_context_builder.py`, `test_knowledge_resolver.py`, `test_hairstyle_consumer.py`, `test_analysis_rules.py`, `test_grooming_engine.py`, `test_learning_controls.py`, `test_e6c_shared_context.py`, `test_style_preferences.py`, `test_ffo_approval_receipts.py`, `test_kp31_lifecycle_isolation.py`, `test_corpus_digest.py`) | 225 | 0 | 0 | Single non-overlapping run (`11.17s`); 1 pre-existing Starlette `TestClient` deprecation warning |

## 2. Corpus & Gate Integrity

- Authoritative corpus: **489** documents (66 published, 9 reviewed, 414 draft; 28 schemas; 431 claims).
- Full digest verified: `6836d8e7ac7ea78615930631030bc3f533e770b1a2afcc81993f45ec21fc9b98`.
- All 7 K8–K14 production guidance gates verified dormant (`None` / `dormant_fail_closed`).
- `analysis_rules.py`, `grooming_rules.py`, `catalog.py`, `analysis.py`, and Flutter code remain unmodified.
