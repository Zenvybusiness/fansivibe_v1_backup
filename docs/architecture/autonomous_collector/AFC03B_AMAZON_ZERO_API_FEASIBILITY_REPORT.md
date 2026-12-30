# AFC-03B — Amazon-First Zero-API Autonomous Discovery Feasibility Report

**Date:** 2026-12-31  
**Verdict:** **`BLOCKED` for autonomous zero-API discovery; `READY` for founder-assisted zero-API workflow (AFC-03A/03A.2)**  
**Scope:** Zero new migrations, zero persistent DB writes, zero live R2 writes, zero unauthorized downloads/scraping, zero paid subscriptions, zero new model downloads, zero Git commits/pushes.

## 1. Executive Summary
The founder prioritizes **Amazon India (`amazon.in`)** as the initial commercial retailer while holding an Amazon Associates account **without** Amazon Creators API / PA-API credentials.

Autonomous zero-API discovery of live Amazon India product listings is **not legitimately permitted or technically reliable** without API credentials or an authorized feed:
- **Direct Amazon India access:** `BLOCKED` by bot/robot defenses (`503` observed in AFC-03) and prohibited by the Amazon Associates Operating Agreement / Program Policies.
- **Public search engine discovery (`search_web` grounded check):** **0** direct `amazon.in/dp/...` product URLs or verified ASINs returned for `site:amazon.in/dp "oxford shirt" men cotton INR`.
- **Existing AFC-02/AFC-03 campaign (`PLAN-EAE24D02F94C`):** Properly fails closed with **`SOURCE_BLOCKED`** and **`NO_AUTHORIZED_SOURCE`**, returning **0** fabricated candidates.

**Shortest legitimate alternative (zero cost, zero new APIs):** Founder-operated browser-assisted discovery on `amazon.in` + **AFC-03A SiteStripe affiliate link verification** + optional **local `qwen3-vl:4b-instruct` screenshot extraction** (`internal_evidence_only`) for draft entry.

## 2. Evaluation of Zero-API Discovery Methods

| Method | Cost / Access | Legitimate Permission? | Reliable ASIN / Price Discovery? | Verdict |
|---|---|---|---|---|
| **Amazon India direct HTTP / headless scraping** | ₹0 | **NO** — violates Associates Operating Agreement & robots/anti-bot rules | **NO** — `503` robot gate | **`PROHIBITED / BLOCKED`** |
| **Amazon Creators API / PA-API** | ₹0 base; **10 qualifying sales / 30 days** | **YES** (official agreement, 24h price cache, required disclaimer) | **YES** | **`DEFERRED`** (no current access) |
| **Public web search (`search_web`)** | Tool-mediated | Discovery only; **no permission** to scrape/rehost Amazon pages | **NO** — returned `0` direct `amazon.in/dp/` URLs & `0` ASINs | **`INSUFFICIENT`** |
| **Brave Search API** | $5 free credit/mo, then $5 / 1,000 queries (card required) | Permitted web-index query only; **not** Amazon scraping/caching permission | Partial URL hints at best; prices/availability stale/missing | **`NOT ADOPTED`** (card required; still cannot acquire Amazon facts) |
| **Google Programmable Search JSON API** | Legacy JSON API sunsetted/closed to new customers; Element Paid API $5 / 1,000 queries | Display-restricted; **no** Amazon data license | No SLA for live Amazon India prices/stock | **`NOT ADOPTED`** |
| **SerpAPI (Amazon/Google SERP scraper)** | 250 free/mo; paid $25+/mo | **Risky for Associates:** third-party SERP scraping of Amazon does not grant Associates Program compliance | Technically returns SERP fields, but violates founder rule against unauthorized scraping services | **`REJECTED`** |
| **Founder-operated browser-assisted research** | ₹0 (existing browser + Associates SiteStripe) | **YES** — human browsing + official SiteStripe text link | **YES** (ASIN, title, brand, variant verified by human) | **`RECOMMENDED (INITIAL)`** |
| **Manufacturer-authorized product info / D2C catalogs referencing Amazon** | ₹0 (written brand permission) | **YES** with written authorization | **YES** where brand shares SKU/ASIN mapping & licensed photos | **`VIABLE (FUTURE/PARALLEL)`** |
| **Permitted structured metadata (JSON-LD)** | ₹0 | Only on **explicitly authorized** brand/partner domains (not Amazon) | **YES** on authorized D2C Shopify/brand sites | **`VIABLE FOR AUTHORIZED D2C ONLY`** |
| **Local screenshot extraction (`qwen3-vl:4b-instruct`)** | ₹0 (local RTX 3050 6GB, already installed) | `internal_evidence_only`; **cannot** replace internet search or verify live price/stock | Good OCR on human-captured screenshots (`9/9` synthetic in AFC-04) | **`FALLBACK EXTRACTOR ONLY`** |

## 3. Existing Infrastructure Reused (Zero Duplicates)
- **Planner:** `backend/app/domain/services/collection_planner.py` (`CollectionObjective`, `generate_collection_plan`)
- **Discovery:** `backend/app/domain/services/product_discovery.py` (`generate_research_queries`, `run_discovery_task`, `canonicalize_product_url`)
- **Source Registry:** `backend/app/domain/services/source_acquisition.py` (`SOURCE_REGISTRY`, `validate_safe_url`, fail-closed)
- **Affiliate Gate:** `backend/app/domain/services/affiliate_verification.py` (`verify_amazon_affiliate_link`, `filter_customer_eligible_offers`)
- **Vision OCR:** `backend/app/ai/screenshot_product_extractor.py` (pinned `qwen3-vl:4b-instruct`, `num_ctx=4096`, `num_predict=512`, quote-grounded)
- **Visual Rights Gate:** `backend/app/domain/services/visual_acquisition.py` (fail-closed `approved_for_public` + evidence)

## 4. Local AI Operating Constraints (`qwen3-vl:4b-instruct`)
- Hardware: RTX 3050 6 GB VRAM, ~16 GB system RAM.
- Sequential single-image processing only; `num_ctx=4096`, `num_predict=512`, `temperature=0.0`, `timeout_s=30.0`.
- Zero concurrent GPU-heavy customer app workloads (Mode B dedicated session).
- No new model downloads.
- Never used as an internet search engine or source of current product facts.
- *Runtime note:* `ollama list` could not connect to the Ollama daemon from inside the isolated shell sandbox; no model downloads or daemon restarts were attempted.
