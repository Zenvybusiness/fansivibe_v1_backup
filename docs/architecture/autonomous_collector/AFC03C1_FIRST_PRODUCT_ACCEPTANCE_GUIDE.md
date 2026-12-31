# AFC-03C.1 — First Real Product Acceptance Guide

**Date:** 2026-12-31  
**Target:** First real Amazon India product in an **isolated disposable environment** (zero writes to `fansivibe_catalogue_dev` or live R2).

---

## 1. Required Founder Inputs (1 Real Product)
1. **Original Amazon product URL:** `https://www.amazon.in/dp/<ASIN>`
2. **Verified ASIN & variant ASIN:** 10-character uppercase ASIN
3. **Permitted product info:** only verified descriptors (leave unknowns blank)
4. **Optional screenshot:** 1 product page screenshot PNG/JPG (≤10 MB) for sequential `qwen3-vl:4b-instruct` OCR (`internal_evidence_only`)
5. **Owned or licensed product image(s):** with non-empty `rights_evidence_ref` (never Amazon product photos or cropped screenshots)
6. **SiteStripe Short Link:** genuine `https://amzn.to/...` generated manually in your normal browser (with active `fansivibestor-21` tag)

## 2. Host Verification Commands (Disposable PG16 + Studio)
```bash
# 1. Confirm server config (do NOT set AMAZON_MOBILE_APP_APPROVED=true until approved)
export AMAZON_ASSOCIATE_TAG=fansivibestor-21
export AMAZON_MOBILE_APP_APPROVED=false

# 2. Confirm local Ollama vision model (zero downloads)
ollama list | grep qwen3-vl:4b-instruct

# 3. Run regression tests
backend/.venv/bin/pytest \
  backend/tests/test_afc02_collection_planner.py \
  backend/tests/test_afc03_product_discovery.py \
  backend/tests/test_afc03a_amazon_affiliate.py \
  backend/tests/test_afc04_product_acquisition.py \
  backend/tests/test_afc05_visual_acquisition.py \
  backend/tests/test_unified_catalogue_v1.py \
  backend/tests/test_vc07b1_combined_studio.py -q

# 4. Run isolated Brave CDP acceptance against disposable PG16 (cloned from 0054, dropped cleanly)
node backend/scripts/afc03a2_amazon_cdp.mjs
```

## 3. Expected First-Product Result
- Draft created with `publication_status=not_published`, `auto_publish_allowed=false`.
- `OfferPriceHistory` row count for Amazon offer = **`0`**; non-Amazon offer = **`>= 1`**.
- Short Link saved as **`FOUNDER_ATTESTED_UNVERIFIED_DESTINATION`** (`customer_eligible=false`, `buy_url=null`) until independent destination proof and mobile app approval exist.
- Zero live R2 uploads; zero customer publication.
