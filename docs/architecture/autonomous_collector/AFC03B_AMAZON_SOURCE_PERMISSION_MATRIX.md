# AFC-03B — Amazon India Source Permission Matrix

**Date:** 2026-12-31  
**Principle:** Public accessibility is **not** permission to scrape, store, cache, rehost, or republish commercial content.

| Activity | Amazon India (No API / Zero-API) | Amazon India (Future Creators API / PA-API) | Amazon Associates SiteStripe (Manual Founder) | Local `qwen3-vl:4b-instruct` Screenshot OCR |
|---|---|---|---|---|
| **Product discovery (search / URL finding)** | **Prohibited** via automated scraping/bots; manual browser search allowed | **Permitted** within API quotas | **Permitted** (founder browses `amazon.in` directly) | **Not capable** (offline model; no internet search) |
| **Automated data extraction (HTML/JSON scraping)** | **Prohibited** (Associates Operating Agreement & anti-bot rules) | **Permitted** via official API endpoints only | **Manual only** (human reads product page) | **Internal assist only** on founder-captured screenshot |
| **Internal processing (normalization / matching)** | Not applicable without permitted source | **Permitted** subject to license & 24h cache limits | **Permitted** for founder-verified draft facts | **Permitted** (`verification_status=unverified_ocr`) |
| **Persistent storage (DB caching)** | **Prohibited** for scraped pricing/availability/images | **Restricted** — pricing/availability max **24-hour cache**; no permanent price-history DB | **Permitted** for canonical URL, ASIN, affiliate link, founder-entered descriptors (do not hardcode static un-refreshed prices) | **Internal evidence only** (`internal_evidence_only`; never auto-published) |
| **Customer display (Discover UI)** | **Blocked** without verified offer & permitted data | **Permitted** with mandatory disclaimer & timestamp | **Permitted** once `AFC-03A` returns `VERIFIED` (`buy_url == affiliate_url`) & founder approves draft | **Not permitted directly**; requires founder confirmation |
| **Image hosting / R2 rehosting** | **Prohibited** (no downloading/copying/rehosting Amazon images) | **Restricted** (API-served dynamic URLs only; no external permanent rehosting or alteration beyond proportional resize) | **Not provided** (SiteStripe image widgets phased out/restricted; use licensed brand/original images for R2) | **Never** publish cropped screenshots as customer product images |
| **Affiliate promotion / buying link** | **Blocked** (`affiliate_verification.py` excludes unverified sole Amazon offers) | **Permitted** with registered Associates tag | **Permitted** (text links + required disclosure: *"As an Amazon Associate, I earn from qualifying purchases"*) | **Not applicable** |
| **Price & availability display rules** | Static scraped prices **prohibited** | Live API + timestamp + Amazon accuracy disclaimer required | Omit static price or mark timestamped/subject to change on `amazon.in` | Do **not** publish OCR price as live price |

## Mandatory Compliance Disclosures (Customer UI)
1. Affiliate disclosure before/near affiliate links: *"As an Amazon Associate, I earn from qualifying purchases."*
2. When displaying any price/availability (once permitted): show UTC/local last-checked timestamp and standard Amazon accuracy disclaimer.
3. Unverified shortened links (`amzn.to`, `amzn.in`, `a.co`) **remain blocked** unless paired with an expanded `amazon.in` destination URL matching the verified ASIN.
