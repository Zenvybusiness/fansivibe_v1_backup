# AFC-01 — Local AI Operating Strategy (`DEC-083` / `AFC-D3`)

**Date:** 2026-12-30  
**Hardware:** RTX 3050 6 GB Laptop GPU (`5.7 GiB` free VRAM), i7-13650HX, `15 GiB` RAM (`3.6 GiB` free).  
**Model retained:** **`qwen3-vl:4b-instruct`** (`3.3 GB`, `Q4_K_M`, `num_ctx=4096`, `num_predict=512`, **no new model downloads**).

## Two Operating Modes
1. **Mode A — Customer Application:** Runs Flutter + FastAPI + PostgreSQL + Ollama + customer-facing AI. Bulk acquisition workloads stay **paused** so VRAM stays reserved for customer requests.
2. **Mode B — Dedicated Collection Session:** Runs FastAPI/acquisition entry point + PostgreSQL + Ollama + acquisition + Pillow processing. Flutter frontend is not required.

## Concurrency & Future AFC-10 Requirements
- **Strict rule:** Exactly **one** GPU-heavy Ollama inference workload at a time (sequential single-image calls).
- **No new model router** or model downloads now.
- **For AFC-10:** Add a lightweight DB-backed lock (`gpu_lease`) ensuring background collection pauses when Mode A customer inference is active, plus RAM headroom check before launching batches.
