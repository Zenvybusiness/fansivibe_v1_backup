# AFC-01 — Fashion Intelligence Enrichment Contract

**Date:** 2026-12-30  
**Constraint:** Reuse existing M2/M3/M4 contracts ([catalogue_intelligence.py](file:///home/tony/projects/fansivibe_v1_backup/backend/app/application/catalogue_intelligence.py)). **Zero** changes to authoritative M3 knowledge corpus or M4 scoring policies.

## 1. Strict Fact vs Guidance Separation
| Layer | Source | Allowed Storage | Editable by AI? |
|---|---|---|---|
| **Verified product facts** | Retailer JSON-LD / feed / supplier / founder | `catalogue_entries`, `product_variants`, `retailer_offers`, `product_observations` | **No** (observation only; founder verifies) |
| **General product intelligence** | Read-only M3 knowledge links (`doc_id`) + grounded guidance | `catalogue_knowledge_mappings` + `details_json.guidance` | **Draft suggestion only**, grounded in verified facts |
| **Customer-specific suitability** | Dynamic M2 + M4 evaluation at request time | **Never pre-baked into catalogue rows** | **No** (runtime only; never fabricate % scores) |

## 2. Enrichment Outputs (Grounded Only)
- Style compatibility, color relationships, occasion suitability, outfit/accessory pairings, fit & material/care notes, limitations & uncertainty.
- If a product lacks verified `material`, `fit`, or `pattern`, enrichment **must omit** claims depending on that missing attribute (e.g., never call a shirt "Oxford" solely from a search query).
- Overlay status drift (`term-fitted-top`, `term-oxford-shirt`, `term-pleated-trousers`, `term-trench-coat`, `term-wide-leg-jeans`) remains explicitly surfaced as read-only metadata.

## 3. Shared Consumer Contract (Flutter)
All customer surfaces read from the **same published unified catalogue**:
- Discover (`For You` / `Trending` / Category / Detail)
- AI Stylist (context handoff & grounded retrieval)
- Wardrobe (outfit compatibility evaluation)
- Home recommendations
- Profile (`SavedLooks` with `DEC-079` unavailable/takedown lifecycle)
