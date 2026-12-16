# D1.4D — Product Availability, Budget, and Currency Report

## 1. Product Availability & Candidate Scope

- Hard filtering (`candidate_filters.filter_candidate`):
  - `in_stock_only=True` requires `product.availability is True`; `in_stock_only=None` (default in `PersonalizeForYou`) allows `True`, `False`, or `None`.
  - `has_price=True` requires `product.price is not None`; `include_synthetic=False` excludes `is_synthetic` or `is_fixture`.
- Scoring (`personalization.score_product_candidate`, 0–15 pts `budget_availability`):
  - `product.availability is True` -> +5.0 pts (`"In stock and available"`); `None` -> neutral (`"stock_availability"`).
  - `product.price is not None` -> +5.0 pts; `None` -> neutral (`"product_price"`). Unknown price is never coerced to `0.0`.
  - `prefs.max_price is not None`:
    - Requires `product.price is not None`, `prefs.currency`, `product.currency`, and `pref_cur == prod_cur` -> +5.0 pts if `product.price <= prefs.max_price`.
    - Currency mismatch -> 0 pts, neutral (`"currency_mismatch"`), no silent FX conversion.
  - `prefs.max_price is None` -> +5.0 pts if `product.price is not None`.

## 2. Six Budget Types Distinguished

1. **Persistent `OwnerContext` budget (`min_budget`, `max_budget`, `budget_currency`):** Not read by `PersonalizeForYou` or `score_product_candidate` (which read `min_price`, `max_price`, `currency`). Never silently substituted.
2. **Temporary `RequestContext` budget (`request_budget_cap`, `request_budget_currency`):** Not read by `PersonalizeForYou`; in `AssembleCompleteLooks` it can supply request-scoped `max_budget`/`budget_currency` without persisting.
3. **Explicit catalog price filters (`ProductFilterCriteria.min_price`/`max_price`/`currency`):** Hard filter in `filter_candidate`; `min_price` is hard-filter only (not scored).
4. **Recommendation budget score (`score_product_candidate`):** 0–5 pts out of 15 pts `budget_availability`.
5. **Hard affordability exclusion (`PersonalizeForYou`):** Merges `criteria` with `user_prefs.min_price`/`max_price`/`currency` into `hard_criteria`.
6. **Complete Looks subtotal budget (`assemble_look_combinations`):** Catalog price sum across slots `<= max_budget`, wardrobe items cost ₹0, currency mismatch or unknown price excluded when `max_budget is not None`. `max_budget=0.0` is preserved as zero (not missing).
