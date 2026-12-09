# KE1 — Fashion Knowledge Gap Analysis and Collection Requirements

Status: **Gap analysis complete (offline, KE0-traced). No knowledge collected,
no functionality implemented, KE2 not begun.** Priorities/track allocations are
**proposals for review** (§X), not approved decisions. Gap classifications
G01–G18 are investigation-only; gap IDs `GAP-###` are KE1-local.

Companion files in this directory: `KE1_gap_register.csv` (29 gaps),
`coverage_target_reconciliation.csv` (11 domains), `KE1_pilot_37_register.csv`
(37 entries), `KE1_workstream_priority_matrix.csv` (29 rows).

## A. Executive summary

The corpus is **structurally complete but evidence- and consumption-incomplete**:
489 documents validate and digest-match, yet 0/431 claims are professionally
reviewed, most entities are draft, visuals have no recorded rights, and all
K8–K14 guidance is dormant. The largest *counting* problems are unit
definitions, not missing names: KE9A's "86" is 19 garment identities + 67
supporting concepts; KE7's "38" mixes beard styles with grooming activities;
KE8's target mixes colors with palettes (palettes currently = 1 rule payload,
0 entities); KE10's reusable base is 14 outfit-kind rules (missed by KE0's
kind mapping, corrected here) with no formula unit; KE5 has no dedicated
entities at all. Of 29 registered gaps: 4×P0, 11×P1, 9×P2, 5×P3 (proposed).

## B. KE0 baseline and methodology

Baseline taken from KE0 inventory (489 docs; 222 terms; 194 rules; 62 rels;
11 aliases; 264 schema attributes ≠ 264 collection fields; 431 claims;
1,038 evidence occurrences = 610 local + 438 external, **194 unique local
evidence targets**, 2 claims without evidence; 61 images rights-unrecorded).
KE0 correction recorded here: 25 "unmapped" rules resolve to kinds
`outfit` 14, `user_style` 7, `None` 3, `climate` 1 — KE10's rule base is the
14 outfit-kind rules, not zero. Targeted corpus checks this session supplied
pilot identities, dangling-target IDs, and evidence-uniqueness counts.

## C. Collection-unit definitions (proposed, pending §X approval)

| Domain | Collection unit (proposed) | Explicitly NOT the unit |
|---|---|---|
| KE5 Face | face characteristic mapped to existing appearance attributes | new measurement categories |
| KE6 Hair | hairstyle identity; variant only via `variant_of` | family as separate countable entity |
| KE7 Beard/Grooming | beard/moustache **style** and grooming **activity** (two units) | supporting attributes (density/length) as entities |
| KE8 Color | individual color; palette = separate unit of member colors | palette-as-rule-payload (current state) |
| KE9A Garment | garment identity | textile/material/pattern/fit/silhouette (supporting vocab) |
| KE9B Footwear | footwear identity | construction attributes |
| KE9C Accessory | accessory identity per category | category label alone |
| KE10 Outfit | reusable outfit **formula** | generated look, saved look, fixture |
| KE11 Aesthetic | aesthetic identity | related concept (ASSOCIATED_WITH ≠ alias) |
| KE12 Occasion | occasion **scenario** (unit TBD, X6) | personal preference, customer event |
| KE13 Trend | methodology rule (stable) / observation (dynamic, never an entity) | observation-as-entity |

## D. Coverage target reconciliation

Full table: `coverage_target_reconciliation.csv`. Headlines (proposed target →
comparable existing → estimated additional): KE6 100 → 22 → ~78 identities;
KE7 40 → unknown subset of 38 (unit split first); KE8 100 → 18 colors + 0
palette entities → ~82 (if unit=colors); KE9A 150 → **19** identities (not 86)
→ ~131; KE9B 40 → 3 → 37; KE9C 50 → 6 → 44; KE10 150 → ≤14 rules, formula
unit undefined → unknown; KE11 25 → 18 → ~7; KE12 60 → ≤22 scenarios (+6
climate) → 32–38 pending X2/X6; KE5 coverage-based → 0 dedicated, distributed
knowledge exists → unknown pending X1; KE13 continuous → 6 methodology rules.
489 and 222 were **never** subtracted from 715.

## E. Face and appearance gaps (KE5)

GAP-001 (G01+G07, P0): zero dedicated entities; concepts distributed across
KE6/KE7 docs. Adequately represented indirectly: face-shape→style principles
inside grooming/hair rules. Missing: reusable characteristic representation +
canonical face-relationship attributes. Belongs partly to User Model/
Appearance Intelligence (input quality, Prompt 60) and partly to Module 4 D2 —
not collection alone. Pilot: 3 completions on existing records.

## F. Hairstyle gaps (KE6)

GAP-002/003/027: 22 draft identities exist (buzz, caesar, brush cut, blunt
fringe crop…); all partial — construction/length/texture/fringe/volume
attributes, evidence review and DEC-035 visuals missing; longer styles absent.
K7.7B.3 paused-workstream completion is a dependency, distinct from collection.

## G. Beard and grooming gaps (KE7)

GAP-004/005: unit-type classification is the P0 prerequisite (beard styles /
moustache styles / facial-hair attributes / grooming activities / supporting
concepts are commingled in 38 terms). Then attribute completion + review +
visuals. Beard vs general-grooming journey distinction preserved; no medical claims.

## H. Color and palette gaps (KE8)

GAP-006/007/008: 18 colors (6 published); palettes = 1 rule payload
(`rule-color-palette-vocabulary`), 0 entities — palette unit needs X4.
Skin-tone relations limited by absent visual references; exact/approximate
bridge preserved; no unsupported suitability claims.

## I. Garment gaps (KE9A)

GAP-009/010: 19 identities vs 67 supporting terms; ~131 identities to target;
neckline/collar/sleeve/length/waist/volume attributes sparse in payloads.
Physical fit/size conversion is **deferred functionality (G16), not a
collection gap** — explicitly separated.

## J. Footwear gaps (KE9B)

GAP-011: 3 published identities with empty display names; construction/sole/
heel/comfort largely schema-level. ~37 identities to target. Existing
garment/outfit contracts mostly sufficient; no new schema proposed in KE1.

## K. Accessory gaps (KE9C)

GAP-012/013: 6 identities; eyewear/watches/headwear absent; optical-fit
claims unsupported (recorded limitation, GAP-013).

## L. Outfit gaps (KE10)

GAP-014/015: 14 outfit-kind rules (`rule-k11-*`) are the reusable base;
formula unit undefined (X5). Dynamic generation/ranking gaps are Module 4 D6
(G14), not collection. K11-on-K9/K10 composition preserved.

## M. Aesthetic gaps (KE11)

GAP-016/017/018: 18 identities + 3 culture; ~7 to target; characteristic
relationships sparse. Dangling targets `modernism` (rel-minimalist-inspired-modernism)
and `hip-hop` (rel-streetwear-popularized-hiphop) — G01/G07 pending contract
verification, **not** labelled broken.

## N. Occasion and lifestyle gaps (KE12)

GAP-019/020/021: 22 draft terms with rich practical payloads, 0 published;
scenario unit (X6) and climate ownership (X2: 6 terms cold/hot/humid/rain-wet/
variable/windy) undecided; 7 `user_style` + 3 null-kind rules need domain
assignment. Constraint precedence = Module 4 D5 (G14), not collection.

## O. Trend and operational gaps (KE13)

GAP-022: 6 methodology rules, 0 entities by design. Missing = live provider
access + demand source (G16), `DEMAND_SIGNAL_AVAILABLE=False` preserved;
search/media attention never represented as demand; M14.4 deferred-not-superseded.

## P. Attribute, principle and relationship gaps

GAP-024 (P0): 264 schema attributes ≠ collection fields — shared-definition
reconciliation is KE2 design input (register here, design there). Population
gaps concentrated in term payloads (identity present, attributes partial).
Relationship gaps: cross-domain links (appearance↔hair/beard, color↔garment,
garment↔footwear/accessory) exist only as the 62 recorded relationships;
missing-link analysis per pair is in the register (GAP-014/016/017/018 rows).

## Q. Evidence and review gaps

GAP-023 (P0, Governance): 429/431 claims evidence-linked (2 unsupported —
identify in KE3); 1,038 occurrences but only 194 unique local targets →
source registry needed (KE3); external unique count not determinable from
inventory fields (recorded unknown). **All 431 claims need professional
review**; essential decision-affecting claims first (KE3 to order). Review ≠
publication ≠ release authorization (DEC-032/033/034, K15.3 preserved).

## R. Visual collection gaps

GAP-025 (P1, Track C): 61 assets rights-unrecorded = G10+G11 everywhere;
entity-linked visuals ~absent (5 corpus metadata refs). Pilot-first: per-style
front/side/back (KE6), beard views, footwear profiles, swatches — rights
policy decision X7 before collection. 1,615-reference roadmap target treated
as provisional; importance is per-entity, not uniform. DEC-035 preserved.

## S. Runtime and Module 4 gaps

GAP-026 (G12+G14): dormant ≠ missing. Knowledge represented-but-dormant maps
to Module 4 D3 (fashion intelligence consumption); combined behavior to
D0/D1/D4/D5/D6/D8; explanation grounding D7. Representation→consumption
leaks (loaded-not-evaluated, evaluated-not-deciding) are Module 4 design
inputs, inventoried in `KE1_workstream_priority_matrix.csv`.

## T. Customer outcome priorities (proposed)

P0: unit definitions X1/X3 (§X), evidence/review foundation (GAP-023),
attribute reconciliation (GAP-024). P1: pilot domains (KE6 completion, KE7
classification+completion, KE8 palette unit, KE9A/B identity waves, KE10
formula unit, KE12 review path, visuals pilot-first, appearance input
quality). P2: breadth waves (KE8 colors, KE11, climate/user_style
classification, K7.7B.3). P3: eyewear-fit boundary, trend providers, hip-hop
identity, constraint precedence. Rationale per gap in register
(customer impact + dependencies); no numerical scores invented.

## U. Proposed initial pilot inventory (37)

`KE1_pilot_37_register.csv` — distribution unchanged from proposal
(3 face completions on existing KE6/KE7 records, 5 hair, 3 beard, 5 color/
palette, 5 garment, 3 footwear, 3 accessory, 5 outfit-formula extractions
from real `rule-k11-*` IDs, 2 aesthetic, 3 occasion), because KE0 evidence
supports it: mostly **completion/creation-path tests on real records**, 3
TO-CREATE entries (1 hair, 1 color, palette-from-rule) to prove the create
path, 1 palette unit test. Each row: objective, attribute groups,
relationships, evidence/visual requirements, expected internal usage,
integration, acceptance scenario. **Nothing collected yet.**

## V. Parallel development allocation

Track A (collection): KE6–KE12 completion/creation waves. Track B (Module 4):
GAP-015/026/029 → D0–D8 mapping in workstream matrix. Track C (visual):
GAP-025 + per-domain visual rows. Module 2/Appearance Intelligence: GAP-028
(input quality). Governance: GAP-023 + publication path. Module 1: surface
integration of pilot-consumed knowledge. Module 5: verification of pilot
acceptance scenarios. Cycles: 1 Appearance foundation (KE5/6/7 pilot +
evidence), 2 Appearance expansion, 3 Fashion foundation (KE8/9/11/12),
4 Complete outfit intelligence (KE10 + Module 4 D6), 5 Advanced integration
(KE13 providers, precedence).

## W. Exact KE2 requirements (handoff, not workbook design)

KE2 must define Excel structures covering: entity groups per §C units;
shared attribute groups (deduplicated from 264 schema attrs, GAP-024);
domain attribute groups; stable identity (canonical_id create/update
semantics, alias handling); family/variant relations (`variant_of`,
`family`, `subcategory` as populated); reference fields (evidence doc_ids,
relationship endpoints incl. external-identity flag for modernism/hip-hop
class); controlled vocabularies (status, support, source_type, confidence);
conditional-rule structure (when/effect/exceptions); relationship structure
(subject/rel_type/object/conditions); evidence references (kind, locator,
unique-source registry key); review metadata (reviewer, date, claim-level —
currently absent everywhere); visual metadata (entity link, view/angle,
provenance, rights, review — currently absent); unknown/not-applicable
semantics (provenance-confidence model DEC-033 + needs-information states);
update-vs-create identification; versioning/lifecycle (draft→reviewed→
published transitions without KE2 performing them). Unsupported-by-schema
representations (palette-as-entity, outfit formula, face characteristics,
scenario) must be listed separately in KE2 for schema decision — KE1 creates
no schemas.

## X. Decisions requiring approval

- **X1** KE5 unit: dedicated characteristic entities vs distributed completion.
- **X2** `climate` kind ownership (KE12 conditions vs cross-cutting).
- **X3** KE7 target split: beard styles vs grooming activities counts.
- **X4** KE8 target split: individual colors vs palettes; palette entity model.
- **X5** KE10 formula unit definition (what counts as one of 150).
- **X6** KE12 scenario-vs-term unit.
- **X7** Visual rights/provenance policy prerequisite to Track C collection.
- **X8** Dangling aesthetic targets (`modernism`, `hip-hop`): create vs external-identity marking.

## Y. Final KE1 assessment

KE1 complete as analysis: 29 traceable gaps, reconciled targets (with unit
corrections), a ready-to-review 37-entry pilot, and exact KE2 inputs.
No collection, ingestion, review, publication, or Module 4 work performed.
Next step requires approval of §X decisions and this report.
