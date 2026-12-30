# AFC-01 — Customer Card, Quality Gate & Publication Contract

**Date:** 2026-12-30  
**Principle:** A valid JSON v1.0 file is **not** sufficient for publication. Reuse existing Flutter category templates (`clothing`, `footwear`, `accessory`, `grooming_product`, etc.) — **never** generate per-product Dart source files.

## 1. Mandatory B8 Publication Gate (All Must Pass for Commercial Family A)
| Gate | Requirement | On Failure |
|---|---|---|
| Identity | Valid `collection_code`, `brand`, `title`, category/subcategory | Route to `EXCEPTION_MISSING_IDENTITY` |
| Required Facts | Verified non-null category specs (no placeholder strings) | Route to `EXCEPTION_MISSING_SPECS` |
| Evidence | Every claimed fact linked to source observation + timestamp | Block publish |
| Source Auth | Source enabled in `SOURCE_REGISTRY` | Block publish (`BLOCKED_SOURCE`) |
| Primary Media | ≥1 `approved_for_public` image in R2 (`visual_assets`) | Block publish (`BLOCKED_RIGHTS`) |
| Variant Integrity | All `variant_id`s belong to same canonical product | `422 INVALID_VARIANT_OWNERSHIP` |
| Offer Validity | ≥1 HTTPS buying URL + INR price + `last_checked_at` within 14-day TTL | Block commercial publish / mark stale |
| Matching / Conflicts | Zero unresolved `POSSIBLE_MATCH` or hard `CONFLICT` | Hold in WP-04 Match Review Queue |
| M3 Mapping | Valid read-only `doc_id` (if mapped); drift surfaced | Warning / conservative eligibility |
| Customer Contract | Card + detail payload validates against Flutter template schema | Block publish |
| Authorization | Mode 2: explicit founder approval. Mode 3: **DISABLED** | Stay `not_published` draft |

## 2. Publication State Transitions
```mermaid
stateDiagram-v2
    [*] --> discovered
    discovered --> acquiring
    acquiring --> draft_incomplete: missing/blocked
    acquiring --> draft_validating: facts ready
    draft_validating --> exception_queue: gate failed
    draft_validating --> pending_review: gate passed (Mode 2)
    exception_queue --> draft_validating: founder fixes / evidence added
    pending_review --> published: founder approves
    published --> stale_offer: offer TTL > 14d
    stale_offer --> published: offer refreshed
    published --> unpublished: founder unpublishes
    published --> rights_takedown: rights withdrawn (DEC-079)
```

**Zero auto-delete:** Unpublished/takedown items remain owner-scoped in Saved references with unavailable status per `DEC-079`.
