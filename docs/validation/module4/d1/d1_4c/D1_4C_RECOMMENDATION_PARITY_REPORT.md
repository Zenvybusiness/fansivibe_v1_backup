# D1.4C — Recommendation Parity Report

## 1. Legacy-vs-Integrated Comparison

Using `GenerateOutfit.derive_with_reason` (legacy) and `evaluate_outfit_internal` (integrated) on identical synthetic wardrobes and signals (`D1_4C_BASELINE_CANDIDATE_RESULTS.json`):

| Scenario | Legacy Outcome | Integrated Outcome | Parity |
|---|---|---|---|
| `complete_wardrobe_full_signals` | 5-piece winner, `match_score=0.69`, 7 grounded reasons | Exact same winner, sub-scores, `candidate_count=2`, 2-item ranking, `OutfitRecommendation` | **Exact (`leg_rec == int_res.recommendation`)** |
| `empty_wardrobe` | `(None, "empty_wardrobe")` | `(None, "empty_wardrobe")`, `candidate_count=0` | **Exact** |
| `missing_required_category` | `(None, "missing_required_category")` | `(None, "missing_required_category")`, `candidate_count=0` | **Exact** |
| `minimal_wardrobe` | 2-piece winner, `match_score=0.29` | Exact same winner, sub-scores, `OutfitRecommendation` | **Exact (`leg_rec == int_res.recommendation`)** |

## 2. Documented Scope Differences (Non-Defect)

- **Raw `GenerateOutfit` vs AI Stylist (`resolve_effective_occasions`):** When `explicit_occasion=None` and `style_type` is present, `evaluate_outfit_from_combined_input` uses `vibe_mapping.resolve_effective_occasions` (matching AI Stylist `derive_canonical_outfit_recommendation`), which falls back to `dated_event_type` → `preferred_occasions` → `vibe_attrs.default_occasion`. Raw `GenerateOutfit._derive_outfit` only reads `explicit_occasion` + `preferred_occasions` (does not read `dated_event_type` or `style_type`).
- **E7C Cutoff / Guest Isolation:** Integrated path enforces `OwnerIsolationError` on cross-owner records and excludes identifier-only `saved_look_ids` under active cutoff.
