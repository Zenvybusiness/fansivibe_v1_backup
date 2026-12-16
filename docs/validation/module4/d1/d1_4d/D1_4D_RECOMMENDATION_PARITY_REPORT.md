# D1.4D — Recommendation Parity Report

## 1. Scoring & Ranking Architecture Preserved

Verified `personalization.score_product_candidate` (0–100 pts) and `rank_personalized_candidates`:
- **Preference Match (0–40 pts):** category (+10), brand (+10), color (+8), material (+6), fit (+3), silhouette (+3); capped at 40.0.
- **Style Profile Match (0–25 pts):** aesthetic/style_type (+15), `disliked_aesthetics` (reason-only, 0 pts), preferred_occasions (+10); capped at 25.0.
- **Wardrobe Complementarity (0–20 pts):** palette synergy (+10), category gap `< 2` (+5), natural material (+5); capped at 20.0.
- **Budget & Availability (0–15 pts):** `availability is True` (+5), `price is not None` (+5), within `max_price` with matching currency or no `max_price` with known price (+5); capped at 15.0.
- **Tie-breaking:** `(-total_score, -created_at.timestamp(), str(product.id))`.

## 2. Parity Results

Exact legacy-vs-integrated parity (`product_ids`, `scores`, `score_breakdown`, `total_count`, `empty_result`, `tie_breaking`) verified across:
- Authenticated user with preferences, style profile, wardrobe, and budget (`test_product_personalization_authenticated_parity_and_trace_preservation`).
- Guest user (`test_product_personalization_guest_parity`).
- Explicit E5A clear (`test_product_personalization_explicit_clear_does_not_revive_legacy`).
- Deterministic tie-breaking and empty eligible result (`test_product_personalization_deterministic_tie_breaking_and_empty_result`).
- Single-factor counterfactuals (preferred color, style_type, preferred fit, preferred category, wardrobe compatibility, explicit search `q`, and represented-but-unused fields).
