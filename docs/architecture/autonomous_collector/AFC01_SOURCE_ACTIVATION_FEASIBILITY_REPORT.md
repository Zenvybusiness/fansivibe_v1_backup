# AFC-01 — Source Activation Feasibility Report

**Verification date:** 2026-12-30 *(via live official documentation search; no accounts registered, no credentials requested in chat).*

## 1. Candidate Source Matrix

| Source | Current Availability | Cost | Credentials / Eligibility | Discovery & Feed | Image Rights (R2 Rehost) | Verdict |
|---|---|---|---|---|---|---|
| **Admitad India** (`admitad.com`) | **Open** | **₹0** (rev-share) | Publisher signup + per-program approval (Myntra, AJIO, Flipkart) | **Product Feeds (CSV / XML / TSV)** + deep links + publisher API | Per merchant program terms (display ≠ automatic R2 rehost!) | **🏆 #1 Primary Pilot Path** |
| **Cuelinks** (`developers.cuelinks.com/pub_api/v3`) | **Open** | **₹0** (rev-share) | Publisher API token | JSON campaign discovery + affiliate link conversion (`clnk.in`); limited bulk feeds | Per merchant terms | **#2 Fallback / Link Wrapper** |
| **Direct Indian D2C menswear brands** | **Open (outreach)** | **₹0** | Written email/MOU permission per brand | Structured JSON-LD / catalog feed / Shopify `.json` | **Cleanest R2 rehosting rights** when explicitly granted | **🏆 Best Long-Term Rights Path** |
| **Amazon India Associates → `Creators API`** | **Threshold-gated** | **₹0** (rev-share) | PA-API 5.0 phased out → **Creators API (OAuth 2.0)**. **Requires ≥10 qualifying sales in past 30 days** (`AssociateNotEligible` HTTP 403 otherwise) | Search + product metadata + links (once eligible) | License display only — **no R2 rehosting** | **Manual SiteStripe only until 10 sales/30d** |
| **Flipkart Affiliate Direct** (`affiliate.flipkart.com`) | **Restricted / paused for new direct signups** | **₹0** (rev-share) | Existing active accounts can still generate `Fk-Affiliate-Token` | Product API (JSON/XML) + bulk delta feeds | Official API terms only — check rehost clauses | **Use via Admitad if no existing active account** |
| **Optimise (OMG India)** | **Open (vetted)** | **₹0** (rev-share) | Publisher review & brand approvals | Tracking feeds & reporting | Per brand program | **Secondary network** |
| **Authorized supplier catalogues** | **Contract-based** | **₹0** | Signed supplier feed agreement | Full CSV/XLSX/JSON + SKU/GTIN/variants | **Licensed per contract** | **Viable expansion** |

## 2. Strategic Recommendation
- **Primary (5-shirt pilot):** **Admitad India** publisher feed (Myntra / AJIO / Flipkart — zero fixed cost, autonomous CSV/XML discovery) **paired with 1–2 D2C Indian menswear brands** for licensed R2 product images.
- **Fallback:** **Cuelinks API v3** for tracked affiliate link conversion + manual verified screenshots (`qwen3-vl:4b-instruct`).
- **Long-term:** Direct D2C brand partnerships + unlock Amazon **Creators API** once hitting 10 qualifying sales/30 days.
