# AFC-12B.1 — Real Stylist Inference Report

**Date:** 2026-12-31  
**Model:** Local Ollama **`qwen3-vl:4b-instruct`** (`ee4b975b58c1`, `3.3 GB`, zero new downloads, `num_ctx=4096`, `num_predict=200`, `temperature=0.2`).

- **Latency:** **`8.48s`** (genuine live inference, zero mocks).
- **Prompt:** Synthetic Oxford Shirt (`Cotton`, `White`, `Regular Fit`) smart-casual office outfit pairing, explicitly forbidding fit guarantees and invented prices.
- **Actual response:**
  > *"Pair the white synthetic Oxford shirt with dark-wash chinos and a pair of low-profile leather loafers. Add a slim-fit blazer in navy or charcoal for a polished, smart-casual look—ideal for creative or modern office environments. Finish with a minimalist watch and a subtle tie or pocket square to elevate the ensemble without overdoing it."*
- **Checks:** Zero fit guarantees, zero invented prices, zero blocked offers, zero internal OCR/admin leakage.
- **Note:** This verified direct local Ollama inference with the approved model/constraints; full Discover → Product Detail → Ask AI Stylist UI round-trip was not interactively clicked in browser in this pass.
