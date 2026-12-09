# D2.5 — D2.4 Targeted Cleanup Report

## 1. Task A1 — `D2_4_ACTUAL_INFORMATION_AND_KNOWLEDGE_CONSUMPTION_MATRIX.csv` Reconciliation

Updated `docs/validation/module4/d2/d2_4/D2_4_ACTUAL_INFORMATION_AND_KNOWLEDGE_CONSUMPTION_MATRIX.csv` to accurately record:
- `history_learning.saved_look_ids` (identifier-only; excluded fail-closed under active E7C `learning_controls.cutoff`, otherwise permitted grooming look IDs merged into `preferredLookIds` when `learning_controls.enabled=True`, affecting legacy score/ranking/explanation).
- `history_learning.saved_look_records` (optional timestamped `SavedLookRecord` rows; filtered by `learning.allows(row.created_at)` and merged into `preferredLookIds`).
- `appearance.skin.skin_tone`, `appearance.body.body_type`, `appearance.style_type` (read by `grooming_consumer` -> `grooming_rules._completeness`; affect legacy `completeness`, `needs_more_data`, and `confidence` only; zero candidate score/ranking/explanation delta and zero D2.4 skin/body/style-type FFO evaluation).

## 2. Task A2 — Explicit Mixed-FFO Authorization Regression Test

Added `test_mixed_ffo_eligibility_preserves_per_item_boundaries` to `backend/tests/test_grooming_evaluation.py`:
- Combines 1 published test-only receipt-backed FFO rule (`rule-grooming-facial-visual-effects`, `eligible=True`, `customer_eligible=False`, `explanation_eligible=False`) with 1 real draft FFO term (`term-grooming-anchor-beard`, `eligible=False`, `reason="draft_not_eligible"`).
- Verifies per-item `KnowledgeResolver` eligibility remains distinct and aggregate candidate evaluation fails closed (`test_only=True`, `customer_eligible=False`, `usage_eligible=False`, `density_feasibility.status="policy_blocked"`, `"term-grooming-anchor-beard" not in ev.trace.consumed_knowledge_fields`, `classification="isolated_test_only"`).
- Confirmed no authorization-widening defect in `grooming_evaluation.py`.
