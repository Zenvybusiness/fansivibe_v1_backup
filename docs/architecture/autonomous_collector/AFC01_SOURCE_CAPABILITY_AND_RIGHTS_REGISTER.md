# AFC-01 — Granular Source Capability & Rights Register

**Date:** 2026-12-30  
**Policy:** Ten separate permission dimensions per source — **never** collapsed into one Boolean. Fail closed when any required dimension is `false` or `pending`.

| Source ID | Discover | Metadata Acquire | Local Evidence | Image Acquire | Image Display | Image Store (R2) | Derivative/Thumb | Live R2 Auth | Affiliate Link | Publish Eligible |
|---|---|---|---|---|---|---|---|---|---|---|
| `founder_studio` | Manual | `YES` | `YES` | `YES` | `YES` | Per-asset proof | Per-asset proof | Separate gate | Manual | Per B8 gate |
| `research_package` | Manual | `YES` | `YES` | `NO` (URL only) | `NO` | `NO` | `NO` | `NO` | Manual | `NO` until rights |
| `screenshot_ocr` | `NO` | Local OCR only | `YES` | `NO` | `NO` | `NO` | `NO` | `NO` | `NO` | `NO` (`internal_evidence_only`) |
| `admitad_feed` | `PENDING` | `PENDING` | `PENDING` | `PENDING` | Per program | Per program | Per program | `NO` | `PENDING` | `NO` until enrolled |
| `cuelinks_api` | `PENDING` | Limited | `PENDING` | `NO` | `NO` | `NO` | `NO` | `NO` | `PENDING` | `NO` until enrolled |
| `amazon_in` (Creators API) | `BLOCKED` (<10 sales/30d) | `BLOCKED` | `NO` | `NO` | API terms only | **`NO`** | **`NO`** | **`NO`** | SiteStripe | `NO` until eligible |
| `flipkart` (Direct) | `BLOCKED` (restricted signup) | `BLOCKED` | `NO` | `NO` | API terms only | **`NO`** | **`NO`** | **`NO`** | Token only | `NO` until enrolled |
| `d2c_brand_website` | `PENDING` (MOU) | `PENDING` | `PENDING` | Per MOU | Per MOU | Per MOU | Per MOU | Separate gate | Per MOU | Per B8 gate |
| `authorized_supplier` | `PENDING` (contract) | `PENDING` | `PENDING` | Per contract | Per contract | Per contract | Per contract | Separate gate | Per contract | Per B8 gate |

**Note:** A license label or attribution text string alone is **not** conclusive proof of permission — link every asset to a verifiable contract/program/MOU reference.
