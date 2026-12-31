# AFC-07 — Real Product Enrichment Acceptance

**Date:** 2026-12-31  
**Note:** Do not claim broad enrichment accuracy from one genuine product; footwear and hairstyle fixtures below are explicitly **synthetic**.

## 1. Genuine NOBERO Oxford Shirt (`B0H8SWQBNL`)
- Matched authoritative M3 docs: **`term-oxford-shirt`**, **`term-cotton`**, **`term-regular-fit`** (`existing_m3_authoritative`).
- `derived_general_guidance`: `smart-casual` / `business-casual`, `office`, `compatible_colors` includes `navy`, `compatible_footwear` includes `loafers`, `fit_guarantee=False`, `personal_recommendation=False`.
- `unverified_observations`: `price="1299"` preserved outside `verified_facts`.
- `unknown_attributes`: includes `cotton_percentage`, `body_measurements`, `pattern`.
- Deterministic & idempotent: repeat execution produces identical dict.

## 2. Synthetic Category Coverage
- **Synthetic Footwear (`Loafers`):** `enrichment_scope="footwear"`, matched **`term-loafers`**, `layering_compatibility=None`, `outfit_compositions=None`.
- **Synthetic Hairstyle (`Textured Quiff`):** `enrichment_scope="non_clothing"`, `compatible_garments=None`, `compatible_colors=None`.
- **Conflict Test:** `verified_facts.color="Coral Dust"` vs `unverified_observations.color="Pink"` surfaced in `conflicts[]`.
