# KE0 — Existing Fashion Knowledge Inventory

Status: **Investigation complete (offline, source-traced). No knowledge modified.**
Evidence tags: **[G]** generated this session from repository sources into the CSVs
in this directory · **[P]** prior verified baseline (`CURRENT_STATE.md`, K15.5 closure) ·
**[S]** source inspection this session. Generated CSVs are derived investigation
artifacts, **not** a new authoritative knowledge store.

## A. Executive summary

Existing fashion knowledge lives in four places, only one of which is the FFO
corpus: (1) the **FFO corpus** — 489 documents, 222 canonical term entities,
194 rules, 62 relationships, 11 aliases, 431 annotated claims, digests
recomputed and matching baseline [G]; (2) **operational vocabularies** in code
(style-preference catalog 108 entries, lifestyle catalog 36) [G]; (3) a
**synthetic fixture catalog** (60 Discovery seed products — fixture-only,
excluded from production inventory) [S]; (4) **dynamic trend contracts**
(D6/D7/D9B observations — runtime data, not stable knowledge) [P].
Visual knowledge is thin: 61 Flutter image assets with **no recorded rights/
provenance**, plus 5 corpus image-metadata references [G]. Every one of the
431 claims is evidence-linked structurally and **none is reviewed** [G].
KE1 gap analysis can proceed from these inventories without re-extraction.

## B. Inventory methodology and counting rules

- **Canonical entity** = one `term` document → one `canonical_id` (222 terms,
  222 unique IDs, 0 missing [G]). Aliases (11) attach to entities, never counted separately.
- Rules (194) and relationships (62) are knowledge records, **not** entities.
- Operational records counted per source file; never summed with FFO entities
  as "unique coverage" without the mapping columns in §T.
- Production vs fixture: `fashion_catalog_seed.py` (`fixture=True, synthetic=True`)
  reported separately in `knowledge_sources.csv`, excluded from operational inventory.
- Ambiguities recorded, not resolved: 6 `climate`-kind terms have no KE domain
  mapping; 2 relationship objects are non-canonical (see §P).
- Attribute population denominators = term count of the same `entity_kind`
  (`attribute_population.csv`); optional-missing ≠ defect.

## C. Knowledge ownership and source inventory

See `knowledge_sources.csv` (7 sources: FFO corpus, FFO schemas, style-preference
vocabulary, lifestyle catalog, fixture seed catalog, D6/D7 trend contracts,
Flutter image assets) with path, format, contract, record count, loading
mechanism, consumers, lifecycle and authority class per source [G]. Excel-suitable
as primary maintenance: FFO corpus + schemas only; operational vocabularies are
code-defined references; trend observations and fixtures are not Excel knowledge.

## D. Corpus reconciliation [G]

489 = draft 414 + published 66 + reviewed 9 + deprecated 0; types
222 term / 194 rule / 62 relationship / 11 alias; 28 schemas; 431 claims /
196 claim-bearing documents; 0 reviewed claims; provenance confidence
413 draft-null + 1 draft-set + 66 published-set + 9 reviewed-set.
Digests recomputed via `corpus.load_documents()`/`content_digest`:
published `88bbc3ea…8083`, full `6836d8e7…9b98` — both match K15.5 baseline.
No corpus file differs from HEAD.

## E. Face and appearance (KE5)

**Finding:** no term uses a face/facial/skin/body `entity_kind` — KE5 has
**zero dedicated canonical entities** in the generated mapping [G].
Face/appearance knowledge exists distributed inside grooming (38 terms,
29 rules, 148 claims) and hair (22 terms, 76 rules) documents, K6 facial
styling drafts, and Module 2 appearance observations [P][G]. Required inputs
(face shape, proportions, hairline) are User Model observations, not FFO
entities; evaluator consumption is grooming/hair-internal only. No new
appearance categories are proposed by KE0.

## F. Hairstyles (KE6)

22 hair terms, 76 hair-kind rules, 80 claims, 173 evidence refs, 0 published
terms (all draft internal) [G]. Operational hairstyle usage is legacy pilot
surfaces + K6/K7 internal profiles; K7.7B.3 paused [P]. Per-style dimension
availability (construction/length/texture/density/volume/face-shape/
maintenance/products/barber instructions) maps to term payload keys
(`profile`, `style`, `construction_notes` present on subsets — see
`attribute_population.csv`) and K7 draft rules; dimensions without payload
representation (e.g. view-specific visual references, photographer metadata)
are **unsupported**, recorded as gaps for KE1, not invented here [G][P].

## G. Beard and grooming (KE7)

Largest claim domain: 38 terms, 29 rules, 148 claims, 363 evidence refs,
0 published [G]. Beard-specific vs general grooming is represented at rule
level (`rule-beard-edge-boundaries` pattern: when/effect payloads), purpose-scoped
admission per DEC-036 [P]. Legacy beard/grooming journeys are operational;
K8 guidance is dormant (gate `None`) [P]. No medical/skin-treatment knowledge
exists or is claimed. Visual references: none entity-linked in corpus metadata
for grooming (see §S) [G].

## H. Colors and palettes (KE8)

18 color terms (6 published), 13 rules, 42 claims; exact vs approximate bridge
mapping preserved (personalization `exact_canonical_ids` vs Discovery legacy
`canonical_ids`) [G][P]. Individual colors are terms; multi-color palettes
appear only as rule payload (`palettes` key on 1 rule) — palette-level
knowledge is therefore thin [G]. Skin-tone/undertone relationships exist only
where corpus rules state them; no visual skin-tone references exist [G].

## I. Garments (KE9A)

Largest entity domain: 86 terms across garment (19), garment_construction (15),
silhouette (13), textile (12), material (10), pattern/fit subsets; 30 published
terms; 13 rules; 37 claims [G]. Payload attributes present on subsets:
`family`, `subcategory`, `variant_of`, `construction_notes`, `definition`
(see `attribute_population.csv` for per-kind denominators). FFO attribute
coverage is type-level (fit/silhouette/construction), **not** physical
measurement or size conversion — deferred, not claimed [P]. Operational
product categories exist in the fixture seed catalog (separate, §C) [S].

## J. Footwear (KE9B)

Only 3 canonical terms (all published), 1 rule, 4 claims [G] — footwear is
sparsely represented as independent knowledge and mostly consumed through
general garment/outfit evaluation [P]. Construction/material/formality
attributes exist at schema level (`attributes.csv`) more than at populated
term level [G].

## K. Accessories (KE9C)

6 terms (bag/jewelry/accessory kinds, all published), 5 rules, 9 claims [G].
Eyewear/watches/headwear have no dedicated canonical entities in inventory;
optical-fit claims unsupported [S]. Accessory knowledge is consumed via
outfit evaluation, not a standalone accessory evaluator [P].

## L. Outfits (KE10)

Reusable outfit knowledge = K11 rules (composition of K9+K10) + relationship
records (`LAYERED_WITH` 3, `PAIRS_WITH` 14, `PART_OF` 2) [G]. Fixed catalog
outfits, dynamically assembled looks, user-saved looks and fixture outfits are
**different record classes** and are not counted as general knowledge here;
saved looks are user data (Module 1/2), seed-catalog outfits are fixtures [S].
Duplicate representation noted: outfit compatibility exists in both corpus
rules and legacy operational assembly (`complete_looks.py`) — recorded, unchanged [P].

## M. Aesthetics (KE11)

18 aesthetic terms + 3 culture terms (9 published), 17 rules, 20 claims [G].
`ASSOCIATED_WITH` (18 relationships) is the dominant related-aesthetic link —
related ≠ alias, exact/approximate bridge preserved [G][P]. Characteristic
colors/materials/silhouettes exist only where rules/relationships state them;
no visual aesthetic examples are entity-linked [G]. Catalog membership is
descriptive, never personal identity [A].

## N. Occasion and lifestyle (KE12)

22 occasion terms (0 published), 9 rules, 11 claims; payload keys include the
full practical set on those 22 terms: `occasion_family`, `purpose`,
`typical_activities`, `venue_or_environment`, `expected_participants`,
`possible_dress_requirements`, `practical_requirements`,
`cultural_or_regional_context`, `conditional_characteristics` [G].
Plus 6 unmapped `climate` terms (ambiguity for KE1). General occasion
knowledge ≠ personal preferences ≠ customer events ≠ temporary context —
K13 consumes the last two without persisting them [P].

## O. Trends and operational knowledge (KE13)

0 trend-kind terms; 6 trend rules (K14 methodology drafts), 10 claims [G].
Stable knowledge = those draft rules + D6/D7 signal-kind semantics (DEC-038);
dynamic observations (search interest/media attention/catalog activity) are
runtime data with `DEMAND_SIGNAL_AVAILABLE=False`, synthetic evidence excluded,
provisional freshness policy [P][S]. Individual observations are never counted
as entities. M14 endpoints preserved, M14.4 deferred-not-superseded [P].

## P. Principles, rules and relationships

`principles_and_rules.csv` (194): every rule has `when`+`effect` payloads;
extra keys (`non_equivalence_invariants`, `user_model_fields`, `palettes`,
…) on ≤6 rules each [G]. `relationships.csv` (62): types ASSOCIATED_WITH 18,
PAIRS_WITH 14, IS_A 10, COMPLEMENTS 4, MADE_FROM 4, LAYERED_WITH 3, PART_OF 2,
others ≤1; all 62 subjects are canonical terms; **60/62 objects canonical,
2 objects not canonical terms** (missing-target findings for KE1, rows flagged
`object_is_canonical=no`) [G]. Rules in data but not runtime-consumed:
all draft/reviewed rules whose domains' gates are `None` (customer-wise);
code-only evaluator logic without structured rule representation exists in
legacy paths [P]. No rule was created or repaired in KE0.

## Q. Attribute inventory

`attributes.csv`: 264 schema-defined attributes across 28 schemas (schema file,
type, required flag) [G]. `attribute_population.csv`: term-payload key
population per entity kind (103 kind×attribute rows with denominators) [G].
Defined-but-unpopulated and populated-but-unconsumed attributes are
distinguishable in these files; explicit-unknown semantics live in provenance
confidence (DEC-033), not per-attribute nulls. No Excel columns finalized (KE2).

## R. Evidence and review inventory

`claims_and_evidence.csv` (431 rows): claim_id/type/support, evidence count
(1,038 evidence refs total across corpus [G]), evidence kinds, doc lifecycle,
doc provenance confidence, `reviewed_claim=no` for all 431 [G]. Evidence
references are structurally valid local/curated references; independent
accuracy verification, qualified review, usage approval, publication and
release authorization are separate states (§F of K15.5 closure) — none beyond
"published document" exists for claims. DEC-032/033/034 restrictions preserved.

## S. Visual knowledge inventory

`visual_references.csv` (66 rows): 61 Flutter assets (46 webp, 14 jpg, 1 png;
paths traced, entity linkage **not recorded**, rights/provenance
**unknown-not-recorded**) + 5 corpus metadata references [G]. No hairstyle
visual dataset, no photographer/creator metadata, no usage/commercial/publication
permission records exist in-repo; DEC-035 visual strategy preserved [S].
Image existence proves none of accuracy, identity, review, rights or training
permission. No images downloaded or generated.

## T. Operational catalog reconciliation

`operational_catalog_records.csv` (144 records: style_preferences 108,
lifestyle 36) [G] vs FFO entities: operational codes are preference/lifestyle
vocabularies, mapped to FFO only via bridge (`exact_canonical_ids` in
personalization; legacy `canonical_ids` in Discovery) [P]. The 60-record
Discovery seed catalog is synthetic fixture data — listed in
`knowledge_sources.csv`, excluded from production counts [S]. Hairstyle/beard
operational surfaces consume corpus drafts + legacy code paths, not a separate
hairstyle catalog file [S]. Counts are kept per-source; no merged "unique
entities" total is claimed. No bridge mapping changed.

## U. Runtime consumption matrix

`runtime_consumption.csv` (12 consumers, source-traced) [G][P]: legacy
operational — Discovery, For You, Complete Looks, Profile(user data),
Saved Looks(user data), Fashion Reasoning (published subset only);
inspectable-internal — Hairstyle; integrated-but-dormant — Home/K14, AI
Stylist K13/K14 panels, Beard/Grooming K8, Wardrobe K10, Pack My Bag K13.
Dormant ≠ active customer intelligence. Numeric vs qualitative evidence
distinctions (DEC-032/034) preserved [P].

## V. Collection-readiness baseline

Per-domain factual baseline is `domain_summary.csv` (entities, published terms,
rules, claims, evidence refs, reviewed=0 throughout) [G]. Readiness facts for
KE1: KE5 has no dedicated entities (knowledge distributed in KE6/KE7 docs);
KE9B/KE9C are thin (3 and 6 terms); KE13 has rules but no entities and no
demand data; KE12 terms exist but 0 published; visuals/rights absent
inventory-wide; claims evidence-linked but universe-unreviewed. KE0 sets
**no** collection priorities and does not subtract 489 documents from any
coverage target (different units) — that analysis is KE1's.

## W. Unresolved inventory questions and KE1 handoff

1. `climate` entity kind (6 terms): KE12 sub-domain or cross-cutting? (KE1 to classify.)
2. 2 relationship objects non-canonical: missing terms or dangling references?
3. KE5 face knowledge: distributed-in-KE6/KE7 vs dedicated entity set — KE1 decision.
4. 25 rules with unmapped entity kinds (incl. climate) — domain assignment.
5. Visual asset entity linkage + rights: no provenance records exist to inventory.
6. Palettes: 1 rule carries palette structure; palette entity model undecided.
7. Attribute denominators beyond term payloads (rule/product records) need KE2 column design.
8. Hairstyle dimension coverage (view-specific construction, barber instructions)
   vs K7.7B.3 paused scope — KE1 to reconcile with DEC-035.

**KE1 handoff:** use the 11 CSVs in this directory + this report as the sole
factual baseline; gap analysis and prioritization start from §V/W, not from
re-counting the corpus.

---

*Deliverables in this directory: this report; `knowledge_sources.csv`,
`canonical_entities.csv` (222), `operational_catalog_records.csv` (144),
`attributes.csv` (264), `attribute_population.csv` (103),
`principles_and_rules.csv` (194), `relationships.csv` (62),
`claims_and_evidence.csv` (431), `visual_references.csv` (66),
`runtime_consumption.csv` (12), `domain_summary.csv` (10).*
