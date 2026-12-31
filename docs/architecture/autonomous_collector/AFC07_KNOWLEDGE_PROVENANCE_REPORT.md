# AFC-07 — Knowledge Provenance Report

**Date:** 2026-12-31

- **5-bucket separation enforced in code:** Verified product facts, unverified OCR/source observations, existing authoritative M3 rules, derived general styling guidance, and explicit unknown attributes never mix.
- **No OCR promotion:** `unverified_ocr` observations remain in `unverified_observations` and are never copied into `verified_facts`.
- **No customer personalization:** Zero inference of customer body shape, skin tone, fit requirements, preferences, or purchase intent (`personal_recommendation=False`, `fit_guarantee=False`).
- **No auto-promotion to M3:** `promotes_to_m3=False`.
- **Conflict transparency:** Any disagreement between `verified_facts` and `unverified_observations` is returned in `conflicts[]`.
