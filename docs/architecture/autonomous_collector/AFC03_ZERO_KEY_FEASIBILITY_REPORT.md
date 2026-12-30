# AFC-03 — Zero-Key Discovery Feasibility Report

**Date:** 2026-12-30

| Option | Retailer API Key Needed? | External Credentials? | Cost | Permission / Terms Status | Image Rights | Verdict |
|---|---|---|---|---|---|---|
| **Amazon India direct** | Yes (PA-API) | Yes | Free w/ Associates | **Blocked** (`503` robot gate) | PA-API terms only | **`BLOCKED`** |
| **Myntra direct** | Partner feed | Yes | Free w/ network | **Blocked** (CDN HTTP/2 error) | Partner license only | **`BLOCKED`** |
| **Flipkart direct** | Affiliate API | Yes | Free w/ Affiliate | Technically readable JSON-LD, **no API SLA** | **`rights_check_required`** | **`PARTIAL / NOT AUTHORIZED`** |
| **Affiliate networks (e.g. CueLinks/Optimise)** | No direct retailer key | Yes (network acct) | Free rev-share | **Authorized** once approved | Per program terms | **`RECOMMENDED`** |
| **D2C brand websites (Shopify/feed)** | No | No (written consent) | Free | **Permission required** per brand | Licensed with consent | **`RECOMMENDED`** |
| **Authorized supplier CSV/XLSX/JSON** | No | No | Free | **Authorized** under agreement | Licensed per contract | **`VIABLE`** |
| **Local Ollama (`qwen3-vl:4b-instruct`)** | No | No | Free | Local OCR only (**no internet search**) | `internal_evidence_only` | **Fallback only (Mode B)** |

**Honest conclusion:** Zero authorized live external discovery sources are enrolled today. Therefore, live zero-key autonomous discovery legitimately returns **`SOURCE_BLOCKED`**.
