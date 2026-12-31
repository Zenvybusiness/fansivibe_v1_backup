# AFC-12B.2 — Personalization Acceptance

**Date:** 2026-12-31

- `GET /v1/catalogue/candidates` returned **`200`** on disposable PG16.
- Our quick query-param probe (`excluded_colors=white` vs `preferred_colors=white`) returned `0` items for both (candidate filtering requires authenticated/M2 context or existing catalogue entries matching the endpoint's exact query contract).
- Cofounder-owned M2/M4 personalization engines were left untouched; observable multi-user personalization diff remains **`NOT VERIFIED`**.
