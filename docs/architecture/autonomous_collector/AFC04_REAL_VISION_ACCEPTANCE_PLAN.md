# AFC-04 — Real Screenshot Vision Acceptance Plan

**Date:** 2026-12-30  
**Model:** `qwen3-vl:4b-instruct` (`num_ctx=4096`, `num_predict=512`, sequential 1-image, zero downloads).

## Baseline (Synthetic Only — NOT Real Accuracy)
- Clean `640×320` synthetic PNG: **`9/9` exact fields**, **`0` hallucinations**, **`13.62s` cold load**.

## Real Benchmark Set (Needed from Founder)
1. **Amazon `B0GQRCK5K2`** product screenshot (title, brand, price, MRP, ASIN, specs).
2. **Flipkart `SHTHSANGKYNUMQHY`** live specification table screenshot (fit, collar, sleeve, fabric %).
3. **Myntra `47183710`** product page screenshot (live price, MRP, color, sizes, seller).
4. Optional expansion: 1 dense size-chart table + 1 multi-angle photo.

## Metrics (Kept Strictly Separate from Synthetic)
- Exact field accuracy vs manual ground truth
- Incorrect / hallucinated field count (target: `0` via `raw_text_quote` filter)
- Missing-field recall
- Latency (cold vs warm), GPU VRAM (`nvidia-smi`), and host RAM (`free -h`)
- Retain `qwen3-vl:4b-instruct` if accurate; document smallest fix if not (no model downloads without approval).
