# KP6 Git Baseline and Coordination Guide

## Actual repository state (inspected)

- Branch `main`, HEAD `a4e4380` ("test: update guidance tests with missing repository mocks and parameters"), remote `origin` = github.com/Zenvybusiness/fansivibe_v1_backup.
- Tracked modifications: `CURRENT_STATE.md` (M), `newproject/flutter_application_1/test/garment_guidance_test.dart` (M).
- Untracked (all intentionally new): `backend/app/data/ffo/excel_import.py`, `backend/scripts/knowledge_ingest.py`, `backend/tests/test_ffo_excel_import.py`, `backend/tests/test_kp31_lifecycle_isolation.py`, `docs/validation/MODULE3_FASHION_KNOWLEDGE_FINAL_CLOSURE.md`, `docs/validation/knowledge_expansion/` (all KE/KP documents + staged pilot batches), 3 garment fixture-loader files.
- No parallel-contributor changes detected in the working tree beyond these.

## Before a shared checkpoint commit (review list)

1. Review `git status --short` and `git diff --check` together.
2. Confirm the staged pilot batches under `docs/validation/knowledge_expansion/pilot/*/staging*/` are intended repository artifacts (they are isolated, non-corpus; including them is a founder decision).
3. Do not commit `__pycache__`, `.pytest_cache`, temp files, or any credentials.
4. Confirm corpus digests unchanged (`88bbc3ea…` / `6836d8e7…`).
5. Confirm importer + isolation tests green (52 passed at KP5 baseline).

## Branch recommendation (not created)

- `knowledge-expansion` (Founder A) and `module4-decision-engine` (Founder B), both from the reviewed checkpoint commit.
- Work-area ownership: A owns `docs/validation/knowledge_expansion/**`, corpus/data modules, importer; B owns Module 4 application/domain decision code. Shared files (schemas, `corpus.py`, `*_access.py`, evaluator contracts) require joint approval.
- Integration: regular reviewed merges (per five cycles), never destructive operations; no force-push/rebase of shared branches.
- Note: branching a ChatGPT conversation and branching Git are different; neither equals a production release.
