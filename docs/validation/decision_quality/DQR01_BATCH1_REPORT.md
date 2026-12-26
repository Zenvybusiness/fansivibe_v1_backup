# DQR-01 Batch 1 — Decision Quality Foundation Report

**Date:** 2026-12-26  
**Repository:** `/home/tony/projects/fansivibe_v1_backup` (`main` @ `0b66b35dcb8365e23e96a3a5bc0436af1537c51d`)  
**Status:** **PASS** (no commit, no push, no deploy, no DB mutation)

---

## 1. Files Modified / Created
- **Modified:** `backend/app/domain/services/analysis_rules.py`
  - Added `"brown"` to `_NEUTRAL_COLOR_CODES` (canonical brown from migration `0050_canonical_brown_color.py` / `FD-W02`). **Locked `c02-p/1` `_PALETTE_COLOR_SETS` left untouched** (enforced by `test_c02_palette.py:83-86`).
  - Added `"one_piece"` to `_CATEGORY_SEASON_MAP` and `_CATEGORY_OCCASIONS`.
  - Added `resolve_item_formality(category, *, subcategory=None, title=None)` using explicit subcategory/title keyword cues; unspecified `one_piece` returns `{}` (unknown, never confident casual). **Frozen `_CATEGORY_FORMALITY` left untouched** (enforced by `test_analysis_rules.py:617`).
- **Modified:** `backend/app/domain/services/outfit_compatibility.py`
  - Fixed inverted `_MATERIAL_SEASON_MAP.get(material)` lookup by switching to `_get_season_for_material(...)` and **intersecting** material seasons with category seasons when both are non-empty (so material conflicts genuinely surface).
  - Wired `resolve_item_formality(...)` in place of category-only `_CATEGORY_FORMALITY.get(...)`.
- **Created:** `backend/tests/test_dqr01_benchmark.py` (52-case `dqr01-bench/1.0` regression suite, marked `engineer-proposed`).
- **Created:** `docs/validation/decision_quality/DQR01_BATCH1_REPORT.md` (this report).

## 2. Before / After Evidence

| Metric / Case | Pre-Fix Baseline | Post-Fix |
|---|---|---|
| `_is_neutral_color("brown")` | `False` | **`True`** |
| `"one_piece" in _CATEGORY_SEASON_MAP` | `False` | **`True`** |
| `"one_piece" in _CATEGORY_OCCASIONS` | `False` | **`True`** |
| Material-season lookup (`linen`) | `set()` (inverted lookup) | **`{'spring', 'summer'}`** |
| `Olive Shirt + Beige Chinos + Brown Loafers` color score | `5.0` (false `"bright colors"` warning) | **`20.0`** (false warning **eliminated**) |
| `Olive Shirt + Beige Chinos + Brown Loafers` total | `60.5` | **`65.5`** *(note: see leather-footwear nuance below)* |
| `Linen Shirt + Heavy Wool Trousers` material score | `15.0`, warnings `()` | **`5.0`**, warning `'Potential seasonal conflict across garment materials'` |

## 3. DA-01 Scoring Anomalies (Policy-Preserved — Not Silently Altered)
- `disliked_aesthetics` (`0.0` penalty, reason string only): **explicitly frozen** by `backend/tests/test_e5b_preference_consumers.py:142-167`. Preserved and covered by `DQR-31`.
- No-budget `+5.0` price baseline: **explicitly frozen** by `backend/tests/test_for_you_personalization.py:272,471,559,653`. Preserved and covered by `DQR-32..36`.
- Both require explicit **founder product-policy approval** before changing numeric behavior.

## 4. Newly Surfaced Nuance (Batch 2 Candidate)
Fixing the inverted `_MATERIAL_SEASON_MAP` lookup revealed that `"leather"` is mapped only to `{"winter"}` in `analysis_rules.py:858` (appropriate for leather jackets, overly narrow for leather loafers/belts). As a result, `Olive Linen Shirt + Beige Cotton Chinos + Brown Leather Loafers` now flags `'Potential seasonal conflict across garment materials'`. **Batch 2** should scope material seasonality by category (e.g., leather footwear/accessories vs leather outerwear).

## 5. Verification Executed
- `backend/.venv/bin/pytest -q backend/tests/test_dqr01_benchmark.py backend/tests/test_analysis_rules.py backend/tests/test_c02_palette.py backend/tests/test_e5b_preference_consumers.py backend/tests/test_for_you_personalization.py backend/tests/test_ffo_compatibility.py --tb=short` → **`155 passed, 20 skipped, 0 failed in 2.32s`**.
- `backend/.venv/bin/pytest -q backend/tests/test_recommendation_intelligence.py backend/tests/test_explanation_intelligence.py backend/tests/test_shared_decision_quality.py backend/tests/test_outfit_and_aesthetic_evaluation.py --tb=short` → **`30 passed, 0 failed in 84.16s`**.
- Combined verified DQR-01 Batch 1 total: **`185 passed, 20 skipped, 0 failed`**.
- **Environment limitations:** No Docker/PostgreSQL daemon in sandbox (20 DB-backed tests skipped), no Flutter SDK, no Ollama GPU. No unrelated features modified; no knowledge governance gates bypassed.
- **Git state:** Uncommitted working-tree edits only (no commit, no push).
