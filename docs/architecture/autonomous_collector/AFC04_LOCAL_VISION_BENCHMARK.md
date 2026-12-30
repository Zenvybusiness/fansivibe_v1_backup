# AFC-04 — Local Vision Benchmark (`qwen3-vl:4b-instruct`)

**Date:** 2026-12-30  
**Model:** `qwen3-vl:4b-instruct` (`3.3 GB`, `Q4_K_M`, pinned — does NOT use unavailable `llama3.2-vision` default).  
**Config:** `num_ctx=4096`, `num_predict=512`, `temperature=0.0`, sequential single-image, RTX 3050 6GB Laptop GPU.

## Measured Result — Synthetic Clean PNG Only
| Metric | Result |
|---|---|
| Image | Synthetic `640×320` white-background PNG product card (`9` labeled fields) |
| Elapsed time (cold load) | **`13.62 s`** |
| `ok` / `error` | **`True`** / **`None`** |
| Exact field extraction (`raw_text_quote` grounded) | **`9 / 9` (`100%`)** — `brand`, `title`, `price`, `mrp`, `article_id`, `color`, `material`, `fit`, `seller` |
| Hallucinated extra fields | **`0`** |
| Rights status assigned | **`internal_evidence_only`** (never eligible for customer R2 media) |

## Real Retailer Screenshot Benchmark
- **`NOT TESTED`** (awaiting founder-supplied authorized screenshots of Amazon `B0GQRCK5K2`, Flipkart spec table, and Myntra `47183710`).
- **Important caveat:** Synthetic clean-font accuracy does **not** prove production accuracy on dense, noisy retailer screenshots or size-chart tables.
