# Production Reasoning Model Evaluation (`FDR-06` / `DEC-073`)

Date: 2026-12-28 | **Zero models downloaded. Zero production model activated.**

## 1. Actual Local Hardware & Ollama Baseline (Verified)

- **CPU:** `20` cores
- **RAM:** `15 GiB` total (`6.9 GiB` available), `8.0 GiB` swap
- **GPU:** `NVIDIA GeForce RTX 3050 6GB Laptop GPU` (`6,144 MiB` total VRAM, `5,792 MiB` free)
- **Installed Ollama model:** **`qwen3-vl:4b-instruct`** (`3.3 GB` GGUF, `4.4B` params, `Q4_K_M`, `262,144` context, capabilities: **`["completion", "vision", "tools"]`**)
- **Verified local vision evidence (preserved):** `test_image_analysis_e2e.py` (`19.35s`), `test_p5_1_garment_extraction.py` (`21.43s`), `test_digital_wardrobe_e2e.py` (`23.12s`, 18-step real journey) — **4/4 PASS**.
- **Blocked model-specific test (preserved unchanged):** `test_ollama_reasoning_integration.py::test_live_ollama_reasoning_smoke` (requires `llama3.1:8b`, not installed locally).
- **Config default drift observed (not edited in FC-02):** `backend/app/config/settings.py:115` (`qwen2.5vl:3b`), `backend/app/ai/llm_backend.py:45` (`qwen3-vl:4b-instruct`), `backend/app/config/settings.py:79` (`llama3.2-vision`).

## 2. Reasoning Workload Boundary

- **LLM responsibilities:** Conversational phrasing, customer objective phrasing, context interpretation assistance, tool selection suggestions, fashion explanation prose, structured response drafts.
- **Deterministic M2–M5 responsibilities (never delegated to LLM):** Mandatory exclusions (`recommendation_exclusions`, `excluded_colors`, `never_recommend_aesthetics`), ownership & authorization, persistence, knowledge eligibility/digest (`f36119c1...`), `K8–K14` dormant gates, `QG01–QG08` quality validation, `DEC-054`/`060`/`061` boundaries.

## 3. Candidate Evaluation Matrix

| Dimension | `qwen3-vl:4b-instruct` (Installed, Local) | `llama3.1:8b` (Referenced in smoke test, NOT installed) | Hosted API Reasoning Model (e.g., future approved cloud tier) |
|---|---|---|---|
| **Measured VRAM / Disk** | `3.3 GB` GGUF — **fits comfortably in 6 GB RTX 3050** | ~`4.9 GB` Q4 weights + KV cache — **tight/risks CPU spill on 6 GB VRAM** | 0 GB local VRAM; network-dependent |
| **Capabilities** | `completion`, `vision`, `tools` (Ollama manifest) | Text/tools (no vision) — **unverified locally** | Typically strong text/JSON/tools — **unverified** |
| **Structured Output / Tool Calling** | **Verified locally (FC-03):** `S2_STRUCTURED_JSON` **1.44s PASS**, `S3_TOOL_CALL` **0.51s PASS**, `POST /v1/assistant/chat` `p50=1.54s (3/3 200 OK)` — see [AI_MODEL_RUNTIME_EVALUATION_RESULTS.md](file:///home/tony/projects/fansivibe_v1_backup/AI_MODEL_RUNTIME_EVALUATION_RESULTS.md) | Untested (`test_live_ollama_reasoning_smoke` blocked) | High (estimate; vendor-dependent) |
| **Mandatory Constraint Compliance** | Enforced deterministically by M4/M5 regardless of LLM | Same | Same |
| **Hallucination / Grounding** | Must be bounded by M3/M5; not yet benchmarked | Untested | Vendor-dependent; DPA required |
| **Latency** | `19.35s–23.12s` end-to-end for vision+E2E (text-only unmeasured) | Unmeasured on this host | Unmeasured (est. `0.5–3s` + network) |
| **Privacy** | **100% local — zero external data egress** | **100% local** | Requires DPA, zero-retention & founder approval |
| **Operational Cost** | **$0 incremental** (local dev/QA) | **$0 incremental** (local disk/power) | Metered per-token cost (`FDR-10`) |

## 4. Founder Recommendation

- **Recommended path for V1 local/staging evaluation:** **Do NOT pull `llama3.1:8b` onto the 6 GB laptop GPU solely to turn one smoke test green.** Instead:
  1. Either authorize running a **dedicated text-reasoning acceptance suite against the already-installed `qwen3-vl:4b-instruct`** (measuring JSON validity, tool selection, uncertainty handling, latency, and grounding on our existing 6 GB GPU with zero downloads), **OR**
  2. Authorize a **hosted/server-grade production reasoning model** with an explicit GPU/API budget (`FDR-10`) and privacy DPA (`FDR-11`), and approve the equivalent smoke test contract to replace the `llama3.1:8b`-pinned test.
- Until founder approval is issued, `test_ollama_reasoning_integration.py::test_live_ollama_reasoning_smoke` remains preserved and **`BLOCKED`**.
