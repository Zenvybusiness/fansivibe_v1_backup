# AFC-03B — Amazon-First Operating Contract (Zero-API Assisted Mode)

**Date:** 2026-12-31  
**Status:** **Active operating contract for initial Amazon India launch** (preserves `DEC-082`, `DEC-083`, `DEC-084`).

## 1. Retailer Priority & Source Independence
- **Initial commercial retailer:** **Amazon India (`amazon.in`)**.
- **Deferred providers (preserved in `SOURCE_REGISTRY`, not activated):** Admitad India, Myntra, Flipkart, AJIO, Meesho, D2C brand sites, authorized suppliers.
- **Architectural independence:** `SOURCE_REGISTRY`, `collection_planner.py`, `product_discovery.py`, `product_acquisition.py`, `visual_acquisition.py`, fashion intelligence, and Flutter Discover UI remain source-agnostic. Connecting future authorized providers requires only adding/enabling a capability-scoped adapter.

## 2. Zero-API Assisted Collection Flow (No Creators API Required)
1. **Plan (`AFC-02`):** Generate target slots & research queries (e.g. `PLAN-EAE24D02F94C`).
2. **Human Discovery:** Founder searches `amazon.in` in a normal browser using the generated queries and opens genuine candidate product pages.
3. **Optional Local OCR Assist (`AFC-04`):** For draft speed, founder may capture a screenshot for sequential single-image extraction via `qwen3-vl:4b-instruct` (`num_ctx=4096`, `num_predict=512`, `verification_status=unverified_ocr`, `internal_evidence_only`).
4. **Affiliate Verification (`AFC-03A / 03A.1 / 03A.2`):**
   - Founder copies the official **SiteStripe text link** for the exact product/variant.
   - Founder pastes it into Combined Content Studio (`05 — COMMERCE`), providing expanded destination URL if shortened (`amzn.to` / `amzn.in`).
   - Backend validates HTTPS safety, host (`amazon.in`), ASIN match, variant ASIN match, tracking tag match, and explicit founder confirmation.
   - Any edit to `product_url`, `affiliate_url`, or `variant_id` immediately invalidates verification (`PENDING_REVERIFICATION`).
5. **Visual Rights Rule (`AFC-05`):**
   - Do **not** download, copy, or rehost Amazon product images to R2.
   - Use founder-owned photography or explicitly licensed brand images (`approved_for_public` + rights evidence).
6. **Publish Gate (Mode 2 Default):**
   - Unverified sole Amazon offers **block** commercial publication and never leak to customer `buy_url`.
   - Automatic publication (`Mode 3`) remains **`DISABLED`**.

## 3. Graduation Path to Autonomous Amazon Collection
Once the founder's Associates account qualifies for **Amazon Creators API / PA-API** (10 qualifying sales / 30 days) — or when Admitad India / D2C brand feeds are individually approved — enable the corresponding adapter in `SOURCE_REGISTRY` without rewriting downstream layers.
