# KE3 AI Research Prompt Library

Reusable prompts for AI-assisted researchers. **Instructions to the agent are
binding**: return KE2-compatible rows + evidence; never invent; UNKNOWN beats guessing.
Do not execute at scale in KE3 — pilot use only, founder-audited.

## Universal preamble (prepend to every domain prompt)

> You are collecting candidate fashion knowledge into the KE2 workbook standard
> (Fansivibe_Knowledge_Master.xlsx). Rules: (1) use only sources you actually
> inspect; cite title, locator and section/page for every claim; (2) never
> invent facts, citations, authors, dates or page numbers; (3) separate
> description from recommendation; (4) mark anything unsupported UNKNOWN;
> (5) record conditions, exceptions and limitations per claim; (6) assign each
> claim a class (definition/construction/physical_requirement/
> conditional_compatibility/practical_guidance/styling_tendency/
> aesthetic_interpretation/historical_or_cultural/market_observation/
> observable_characteristic); (7) flag essential vs supporting; (8) propose
> NO new canonical IDs — use existing_canonical_id or proposed_new_identity;
> (9) output rows matching the KE2 field dictionary for the assigned sheet.
> Your output is a draft for human/professional review, never an approval.

## Domain prompts (task core; preamble applies)

- **KE5 Face**: "For characteristic {X} (existing record {ref}): extract only
  general descriptive/styling-principle claims with conditions. No medical,
  diagnostic or attractiveness claims. Map each to existing User Model
  attributes; flag characteristics with no UM input as gaps."
- **KE6 Hairstyle**: "For hairstyle {name/id}: collect construction, current/
  target length, zone characteristics (top/side/back/fringe), texture+density
  feasibility, growth direction, volume, hairline notes, maintenance, styling
  effort/products, barber instructions, adaptations, limitations. Prefer
  barbering-education sources; flag photo-only inferences as unverified."
- **KE7 Beard/Grooming**: "Classify the record first (beard_style /
  moustache_style / grooming_activity / routine / supporting). For styles:
  construction, length, density/growth needs, face relationships, maintenance.
  For activities: instructions + practical constraints. No medical advice."
- **KE8 Color/Palette**: "For {color or palette}: record family/aliases,
  descriptive characteristics, undertone relations ONLY if professionally
  sourced, coordination relations with named counterpart colors, conditions
  (material/lighting). Palettes: list member colors + roles. No unsupported
  personal-suitability claims."
- **KE9A Garment**: "For garment {name/id}: category, construction, fit and
  silhouette concepts (linked refs), neckline/collar/sleeves/length/waist/
  volume, textile/material/pattern refs, layering, formality, practical/care.
  Marketing copy is not fit evidence. No size-conversion claims."
- **KE9B Footwear**: "For footwear {name/id}: category, construction,
  materials, sole/heel, formality, comfort/practical notes, garment/outfit
  compatibility bases. Construction facts only — no orthopedic claims."
- **KE9C Accessory**: "For accessory {name/id}: category, construction,
  materials, color ref, scale, formality, garment/outfit/aesthetic/occasion
  relations with sources. Eyewear: no optical-fit claims."
- **KE10 Outfit formula**: "Express {rule/formula candidate} as a reusable
  pattern: required + optional component slots (refs), compatibility
  conditions (link existing rules), layering, substitutions, adaptations.
  One photographed outfit is an example, never proof of a rule."
- **KE11 Aesthetic**: "For aesthetic {name/id}: characteristic colors/
  materials/garments/silhouettes/patterns/footwear/accessories as sourced
  relations; related aesthetics as ASSOCIATED_WITH-style refs (never aliases);
  historical/cultural claims need scholarly sources; no identity inferences."
- **KE12 Occasion**: "For occasion/scenario {name/id}: dress requirements,
  formality, practical conditions (comfort/maintenance/preparation/budget/
  currency), climate/season refs, travel/packing relevance, adaptations.
  Scope every claim by culture/region/context; no universal dress codes."
- **KE13 Trend (stable knowledge only)**: "For trend concept {ref}: record
  signal semantics, source categories, time windows, geography handling and
  freshness requirements as methodology. NEVER present search/media attention
  as consumer demand. No live data collection."

## Output contract (all prompts)

Return: (a) workbook rows (KE2 fields, UNKNOWNs explicit), (b) evidence rows
for `15_Evidence` (title/author/type/locator/section/limitations), (c) claim
list with class + essential/supporting + support level (direct/conditional/
partial/contradictory/unsupported), (d) conflicts found, (e) fields you could
not support and why. Founder spot-checks support before R2/R3.
