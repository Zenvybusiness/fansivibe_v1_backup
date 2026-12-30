# DA-03A Resolved Gaps and Remaining Blockers

## Resolved

- Fixed the supported garment comparison path so equal-point, equal-unit, equal-definition `length` measurements are compared descriptively alongside `circumference`. Previously the evaluator recognized only circumference despite the existing contract supporting length.
- Added a focused regression test proving the returned difference is descriptive and explicitly not proof of suitable fit.
- Focused verification: `python -m pytest -q tests/test_garment_intelligence.py` — **30 passed**.

## Remaining blockers

1. **Commercial source data and wiring:** verified measurements, ease, exact variant/size system, footwear dimensions, accessory construction, prices and current offers must come from the commercial catalogue owner. Existing consumer fields are documented in `DA03A_SHARED_COMMERCIAL_ATTRIBUTE_REQUIREMENTS.md`; no commercial implementation was changed. Source-rich `GarmentMeasurement` provenance is not demonstrated as wired through commercial candidate conversion.
2. **Physical fit evidence:** no universal ease threshold, footwear fit guarantee, cross-brand size equivalence, foot-length to shoe-size inference, or supported accessory body-point comparison. POL-14/M4-8 boundaries remain active; keep outcomes unknown or policy-blocked.
3. **Appearance candidate facts:** French Crop and Short Boxed Beard candidate-specific numeric hair length, beard growth/density thresholds and maintenance durations are unsupported. Existing DA-01 unknown values remain unknown pending professional review.
4. **Context values:** contracts exist for occasion, activity, preference, budget, weather, wardrobe and practical limits. Real values are request/customer/provider inputs; synthetic fixtures do not supply them. Current product availability and offers need commercial provenance/freshness.
5. **Governance:** professional review, FFO approval receipts, trust configuration, eligibility and release authorization remain pending. No draft knowledge promotion, gate change or production activation occurred.

## Unchanged boundaries

No Flutter, commercial catalogue, storage schema, product data, R2, production gate, customer publication, commit, push or deployment change was made. The only executable change is the narrow measurement comparison correction and its regression test.
