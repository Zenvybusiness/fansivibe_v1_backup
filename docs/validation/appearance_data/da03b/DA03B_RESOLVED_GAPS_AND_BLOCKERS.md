# DA-03B Resolved Gaps and Blockers

## Functional result

No new implementation change was warranted. The existing M4 paths already re-evaluate supplied alternatives, preserve protected items/constraints, hold hard conflicts and unknowns, and expose no-alternative behavior. `OutfitRecommendations.substitutions` restricts output to ranked one-slot changes and holds all other slot IDs and sources constant. Hair and beard pilots independently withhold alternatives that fail target/preservation checks. The 16 focused tests passed.

## Remaining blockers

1. **Candidate pools:** hairstyle and beard evaluators assess supplied canonical alternatives, not a customer-specific pool of eligible, available candidates. A related FFO identity does not provide a product or owned candidate. Actual sourced and review-eligible candidate pools are required for end-to-end selection.
2. **Draft eligibility:** K8–K13 and selected FFO alternative relationships remain dormant/unapproved as captured in ADI-04D and DA-01. No draft relation can become a customer-facing substitution through retrieval alone.
3. **Commercial and physical facts:** actual offer availability/prices, garment/footwear dimensions, material and candidate construction still depend on sourced variant data from the commercial owner. Missing facts remain unknown; POL-14/M4-8 continue to block unsupported fit and comfort decisions.
4. **Appearance review:** French Crop and Short Boxed Beard candidate facts, visual construction accuracy and usage rights still require the DA-01 professional review/governance path. No generated image or pilot identity was promoted as an alternative.
5. **Coverage boundaries:** the executed cases verify core constraints and re-evaluation, but do not assert a universal cross-domain compatibility matrix or a single customer-ready explanation format for every appearance category. Existing evaluators remain the source of explanations/statuses.

## No behavior change

No engine, selector, schema, catalogue, Flutter, FFO, production gate, R2, customer publication, commit, push or deployment change occurred.
