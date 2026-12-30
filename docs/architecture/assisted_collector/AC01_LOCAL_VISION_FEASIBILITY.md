# AC-01 — Local Vision & AI Feasibility Report

**Date:** 2026-12-30  
**Scope:** Feasibility assessment using **actually installed** host hardware and Ollama model (**no downloads, no external APIs, no paid services**).

## 1. Observed Host Environment
| Component | Observed Value |
|---|---|
| **Ollama binary** | `/usr/local/bin/ollama` (running & reachable on `http://127.0.0.1:11434/api/tags`) |
| **Installed model** | **`qwen3-vl:4b-instruct`** (`digest: ee4b975b58c1...`, format `gguf`, family `qwen3vl`, `4.4B` params, `Q4_K_M`, **`3.3 GB`**) |
| **Model capabilities** | `["completion", "vision", "tools"]` (`context_length: 262144`) |
| **GPU** | **NVIDIA GeForce RTX 3050 6GB Laptop GPU** (`6144 MiB` total, **`5792 MiB` free**) |
| **CPU** | 13th Gen Intel Core i7-13650HX (`20` logical CPUs) |
| **RAM** | `15 GiB` total, **`3.6 GiB` available** (`8.0 GiB` swap, `4.5 GiB` used) |

## 2. Config Alignment Defect Found (Important!)
- [llm_backend.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/ai/llm_backend.py) defaults to `qwen3-vl:4b-instruct` (**matches host**).
- [vision_appearance_adapter.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/ai/vision_appearance_adapter.py) and [vision_garment_adapter.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/ai/vision_garment_adapter.py) default `FANSIVIBE_VISION_MODEL` to `llama3.2-vision` (**not installed**).
- **Mitigation for AC-03:** Pass/require `FANSIVIBE_VISION_MODEL=qwen3-vl:4b-instruct` explicitly and fail closed (`analyzer_unavailable`) if absent — never trigger an automatic pull/download.

## 3. Capability Assessment Matrix (`qwen3-vl:4b-instruct` @ 6 GB VRAM)

| Criterion | Feasibility | Assessment & Guardrail |
|---|---|---|
| **Structured JSON output** | **HIGH** | Ollama `/api/chat` supports JSON mode (`format: "json"` or schema), already used in [ollama_reasoner.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/ai/ollama_reasoner.py). Validate strictly with Pydantic/schema check; reject malformed output. |
| **Product title & brand OCR** | **HIGH** | Clear UI screenshots at 1x–2x resolution read cleanly with 4B Q4_K_M VL models. Founder reviews every field before import. |
| **Price, MRP & currency** | **MEDIUM-HIGH** | Reliable on clear typography; occasional confusion between struck-through MRP vs selling price or `₹` vs `Rs.`/`1` artifacts. Enforce deterministic numeric normalization + highlight both MRP & selling price for manual check. |
| **Article ID / SKU / GTIN** | **MEDIUM** | Small dense strings (e.g., `SHTHSANGKYNUMQHY`, `B0GQRCK5K2`) have higher single-character substitution risk (`O/0`, `I/1`, `S/5`). Always flag identifier fields as `needs_manual_confirm`. |
| **Size chart tables** | **LOW-MEDIUM** | Dense multi-column measurement grids frequently shift columns in 4B VL models. Capture as draft grid marked `unverified_table` with mandatory founder sign-off. |
| **Missing field handling** | **MEDIUM** | Prompt must explicitly forbid guessing and mandate `null` for unseen attributes. Post-filter out any attribute not visually present in the raw OCR quote. |
| **Hallucination prevention** | **MEDIUM** | Require each extracted fact to include a short `raw_text_quote` snippet from the screenshot. Values without a quote are downgraded to `null`/warning. |
| **Processing time (est.)** | **GOOD (single image)** | Fits in `5.7 GB` free VRAM with bounded `num_ctx: 4096–8192` (do **not** use default `262144` KV cache or it will OOM/spill to swap!). Expect ~4–12s/screenshot warm, ~10–25s cold load (to be benchmarked in AC-03/AC-06). |
| **Multi-image handling** | **CONSTRAINED** | Because free host RAM is `3.6 GiB`, run **strictly 1 screenshot per inference call** and merge field observations deterministically in Python (never pass 5 full-res images in one prompt). |

## 4. Verdict
**`FEASIBLE WITH GUARDRAILS` (for Mode B Screenshot Extraction)**
- Use **deterministic extraction first** (Mode A JSON-LD/SSR HTML, Mode C XLSX/CSV/JSON).
- Use **`qwen3-vl:4b-instruct`** strictly as an **assisted draft-entry helper** for blocked pages (Amazon, Myntra), with:
  1. Bounded `num_ctx` (`4096`–`8192`).
  2. Sequential 1-image-at-a-time processing.
  3. Mandatory `raw_text_quote` grounding + `verification_status: "unverified_ocr"`.
  4. Manual correction fallback always available in Content Studio.
- **Not benchmarked yet:** Actual end-to-end latency and character accuracy on real Amazon/Flipkart/Myntra screenshots (scheduled for **AC-03 / AC-06** once founder supplies screenshots).
