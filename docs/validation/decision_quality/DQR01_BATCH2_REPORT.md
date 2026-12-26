# DQR-01 Batch 2 — Category-Aware Fashion Rules & Personalization Policy Report

**Date:** 2026-12-26  
**Repository:** `/home/tony/projects/fansivibe_v1_backup` (`main` @ `0b66b35dcb8365e23e96a3a5bc0436af1537c51d`, Batch 1 edits preserved uncommitted)  
**Status:** **PASS** (no commit, push, deploy, or DB mutation)

---

## 1. Changes Implemented
- **`backend/app/domain/services/analysis_rules.py`**
  - Added `_CATEGORY_AWARE_MATERIAL_SEASONS` and `resolve_item_seasons(category, material=None)`:
    - `leather` in `footwear`/`accessories` → `{"spring", "summer", "fall", "winter"}` (year-round).
    - `leather` in `outerwear` → `{"fall", "winter"}`.
    - `cotton` → year-round; `wool`/`cashmere`/`heavy_wool`/`fleece` → `{"fall", "winter"}`; `linen` → `{"spring", "summer"}`; `silk` → `{"spring", "summer", "fall"}`.
    - Unknown materials → `set()` (neutral fallback, never invented).
  - Preserved legacy `_MATERIAL_SEASON_MAP` and `_get_season_for_material` contracts unchanged.
- **`backend/app/domain/services/outfit_compatibility.py`**
  - Wired `resolve_item_seasons(it.category, it.material)` into the seasonal intersection block.
- **`backend/tests/test_dqr01_benchmark.py`**
  - Extended `dqr01-bench/1.0` from 52 → **60 cases** (`DQR-53`..`DQR-60`, marked `engineer-proposed`).

## 2. Before / After Outfit Scores

| Outfit | Pre-Batch-2 Total (Mat) | Post-Batch-2 Total (Mat) | Seasonal Warning |
|---|---|---|---|
| `Olive Shirt + Beige Chinos + Brown Loafers` | `65.5` (`10.0`) | **`75.5` (`20.0`)** | **Cleared (`warn=()`)** |
| `Navy Shirt + Beige Chinos + Brown Loafers` | `65.5` (`10.0`) | **`75.5` (`20.0`)** | **Cleared (`warn=()`)** |
| `Linen Shirt + Leather Loafers` | `57.5` (`10.0`) | **`67.5` (`20.0`)** | **Cleared** |
| `Linen Shirt + Heavy Wool Coat` | `59.5` (`5.0`) | **`59.5` (`5.0`)** | **Preserved (true conflict)** |
| `Cotton Shirt + Leather Shoes` | `62.5` (`10.0`) | **`72.5` (`20.0`)** | **Cleared** |
| `Wool Sweater + Wool Trousers + Heavy Wool Coat` | `67.5` (`5.0`) | **`77.5` (`15.0`)** | **Cleared (`fall, winter`)** |
| `One-Piece Silk Dress + Leather Heels` | `70.0` (`10.0`) | **`80.0` (`20.0`)** | **Cleared (`warn=()`)** |
| `Missing Materials` | `74.5` (`15.0`) | **`74.5` (`15.0`)** | Unchanged (`warn=()`) |

*(Tiny follow-up discovered in `DQR-56`: `heavy_wool` is not listed in `_NATURAL_MATERIAL_CODES`, so winter wool outfit gets `+5` fiber + `+10` season = `15.0` instead of `20.0`. Left untouched to keep scope surgical.)*

## 3. Personalization Policy Proposals (Awaiting Founder Approval — Frozen Production Scoring Unchanged)

### A. Explicit Dislike Policy (`disliked_aesthetics`, frozen by `test_e5b_preference_consumers.py:142-167`)
- **Option A:** Hard exclusion when customer selects "never recommend" (reuses D6 pre-assembly hold pattern).
- **Option B:** Bounded negative ranking penalty (e.g., `-10.0` pts) for ordinary dislikes, clamped `[0, 100]`.
- **Option C (Recommended):** Two-tier model — **hard exclusion** for explicit "never recommend", **bounded soft penalty** for ordinary dislikes, and **deliberate explainable override** when the user explicitly requests that style in the current prompt.

### B. Unspecified-Budget Policy (frozen by `test_for_you_personalization.py:272,471,559,653`)
- Current behavior awards `+5.0` "within budget" points whenever `max_price is None` and `price is not None`.
- **Recommended contract:** Separate *price availability* (`+5.0` when price is known) from *affordability* (`+5.0` only when an explicit `max_price` budget is provided and satisfied; `0.0` + `neutral_dimensions` when unspecified or currency mismatches; never treat missing price as affordable). Migrating to this contract requires updating the 4 frozen baseline assertions in `test_for_you_personalization.py`.

## 4. Verification & Limitations
- `backend/.venv/bin/pytest -q backend/tests/test_dqr01_benchmark.py backend/tests/test_analysis_rules.py backend/tests/test_c02_palette.py backend/tests/test_e5b_preference_consumers.py backend/tests/test_for_you_personalization.py backend/tests/test_ffo_compatibility.py --tb=short` → **`163 passed, 20 skipped, 0 failed in 2.28s`** (exit 0).
- **Not verified in sandbox:** Live PostgreSQL (20 DB tests skipped), Flutter SDK, Ollama GPU.
- **Git state:** Uncommitted working-tree edits only; no commit, push, or deploy.
