# AFC-01 — Autonomous Discovery Feasibility Report (Zero-Key Reality Check)

**Date:** 2026-12-30  
**Honesty rule:** Distinguish **permitted source access** from mere technical reachability, and do **not** claim autonomous zero-key discovery is operational when major retailers block it.

## 1. Evidence from Real-World Probes (`BHI-PILOT-01B.1`)
| Retailer / Source | Zero-Key Direct Access | Structured Data Available | Image Licensing | Autonomous Viability (No API Keys) |
|---|---|---|---|---|
| **Amazon India** | **`BLOCKED`** — HTTP `503` robot/automated-access gate | None without PA-API / Creators API | PA-API license terms only | **`BLOCKED`** (requires Associates / API credentials) |
| **Myntra** | **`BLOCKED`** — HTTP/2 CDN `INTERNAL_ERROR` | Search-indexed snippets only (incomplete/stale) | Partner feed / brand license only | **`BLOCKED`** (requires partner/affiliate feed) |
| **Flipkart** | **`ACCESSIBLE`** — HTTP `200` `schema.org/Product` JSON-LD + SSR HTML | Title, brand, SKU, color, INR price/MRP, stock, seller, sizes, 5 CDN URLs | **`rights_check_required`** (cannot rehost!) | **`PARTIAL`** — metadata reachable, **images blocked from rehosting**, no official SLA without Affiliate API |
| **Brand websites (D2C)** | Varies by brand terms & robots.txt | Often clean JSON-LD / Shopify `.json` catalogs | **Requires written brand permission** | **`VIABLE IF AUTHORIZED`** (highest-quality path with brand consent) |
| **Authorized Supplier / Affiliate Feeds** | Explicit contract/feed URL | Full SKU/GTIN/variant/price/stock/media | **Contractually licensed** | **`HIGH` (Recommended long-term path)** |

## 2. Hard Truth About Zero-Key Autonomous Discovery
> **Blunt finding:** Without **either** (a) authorized retailer/affiliate APIs or feeds **or** (b) written D2C brand/supplier permissions, **fully autonomous zero-key discovery of commercial products with publishable photographs CANNOT meet legal/rights-safe customer publication coverage on Amazon India or Myntra.**
> - Even on Flipkart where JSON-LD is technically readable, **image rights** still block rehosting into R2 without permission.
> - **Never bypass** CAPTCHA, auth, anti-bot gates, or retailer Terms of Service.

## 3. Recommended Realistic Path
1. **Immediate (Zero Cost):** Run **AFC-02..AFC-10** using **permitted D2C/public test fixtures + founder-authorized supplier sheets + Mode 1 fallback** (URL JSON-LD where permitted + local `qwen3-vl:4b-instruct` screenshot extraction).
2. **Short-term Unlock for True Autonomy (Low/Zero Fixed Cost):** Enroll in **authorized affiliate/partner feeds** (e.g., Amazon Associates/PA-API, Flipkart Affiliate, CueLinks/Optimise for Myntra/AJIO) and/or obtain **written permission from 2–5 Indian D2C menswear brands** (Shopify/feed-backed).
3. **Never substitute AI-generated images** for real commercial product photographs.
