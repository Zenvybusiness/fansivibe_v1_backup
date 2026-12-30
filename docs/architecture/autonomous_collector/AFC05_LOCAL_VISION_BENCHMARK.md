# AFC-05 — Local Vision Classification Benchmark

**Date:** 2026-12-30

- **Model pinned:** `qwen3-vl:4b-instruct` (`num_ctx=4096`, sequential single-image, zero downloads).
- **Deterministic-first:** Role keywords/metadata classify first; `vision_classifier` hook invoked only when role is ambiguous (`detail`), with graceful fallback (`vision_classifier_unavailable` warning) verified in `test_04`.
- **Real commercial photo classification benchmark:** `NOT TESTED` (awaiting authorized real product photos; never mixes synthetic benchmarks with real-image claims).
- **Hard ban:** Never infers exact material composition, brand authenticity, SKU, or measurements from appearance alone; never generates fake commercial product photos.
