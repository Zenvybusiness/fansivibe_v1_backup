# KE3 — Source, Research, Evidence and Review Strategy

Status: **Methodology complete. No large-scale collection, no pilot execution,
no approvals created.** Companion artifacts: `KE3_source_registry.csv` (162),
`KE3_claim_evidence_requirements.csv` (13), `KE3_review_workflow.csv` (R0–R7),
`KE3_visual_collection_standard.md`, `KE3_AI_RESEARCH_PROMPT_LIBRARY.md`,
`KE3_pilot_research_review_plan.csv` (37), `KE3_BATCH_ACCEPTANCE_CHECKLIST.md`,
`KE3_KE4_HANDOFF.md`, `KE3_FOUNDER_OPERATING_GUIDE.md`.

## 1. Existing evidence inventory findings (Task A) [computed this session]

- 431 claims; **429 evidence-linked, 2 without any evidence**:
  `rule-general-grooming-combined-appearance#combined-effect-without-support`
  and `rule-general-grooming-practice-routines-and-constraints#missing-evidence-blocks-specific-guidance`
  (both draft, support=`unknown` — self-declared evidence gaps, honest records).
- 1,048 evidence entries: **610 local + 438 external** (KE2 reconciliation stands).
- External: **142 unique URLs**, every entry locator-bearing (section text).
  Top: GQ beard-trimming ×22, training.gov.au SHB barbering PDF ×17,
  bookofbarbering ×16, Beardbrand ×12, aad.org ×12.
- Local: 610 refs → **194 unique target documents**, 508 unique doc→doc edges,
  **0 self-references, 6 back-edges** (reference cycles exist: mutually
  supporting rule clusters). Local refs are internal cross-references —
  they provide consistency, **not independent factual verification**.
- Provenance `source_type` (489 docs): INFERRED 314, AUTHORITATIVE 79,
  PROFESSIONAL 57, INDUSTRY 39. 125 distinct provenance strings; the largest
  are internal synthesis labels ("K10.1 essential…; see claims" ×88) — these
  point *to* claim evidence; they are not themselves evidence.
- Claim support: limited 296, supported 130, unknown 5. Claim types (10):
  practical_guidance 144, construction 102, conditional_compatibility 64,
  definition 52, styling_tendency 26, physical_requirement 16,
  aesthetic_interpretation 12, observable_characteristic 12,
  historical_or_cultural 2, market_observation 1.
- Missing metadata inventory-wide: author/org (partial via provenance strings),
  publication dates, page/section beyond external locators, access dates,
  licenses. Essential-vs-supporting claim role: **not recorded** (RG-09).

Implication: the corpus's evidence *structure* is consistent; its
*independence* is the weak point — local cross-support + INFERRED provenance
dominate. KE3 research must add independent external corroboration for
decision-affecting claims, not more internal cross-refs.

## 2. Source-selection methodology (Task B)

Suitability is judged **per claim**, never per website globally. Categories:

| Category | May support | Must not independently support | Corroboration |
|---|---|---|---|
| Professional education (barbering/cosmetology/textile/footwear textbooks) | construction, physical requirements, practical instruction | personal suitability | reviewer sign-off for feasibility |
| Technical textbooks / manufacturer technical docs | construction, materials, characteristics | universal fit/suitability (bias) | bias noted; second source for HIGH impact |
| Fashion design / styling references | descriptive characteristics, tendencies | universal compatibility | 2+ independent for tendencies |
| Cultural/historical + academic | history, terminology, context | current-state claims | scholarly source required |
| Editorial (GQ, Esquire…) | tendencies, examples | feasibility, construction facts | professional corroboration mandatory |
| Brand content (Wahl, Beardbrand) | technique steps (plausibly) | suitability, universals | product-interest bias; professional second source |
| Community experience | hypotheses only | any factual claim alone | never sole evidence |
| AI assistance | drafting/extraction aid | **never evidence** | human-verified sources only |

No numeric confidence scores are assigned. Commercial bias, date, edition and
scope (hair type, construction variant, region, era) are recorded per source
in the registry (`KE3_source_registry.csv`: 142 corpus URLs classified +
15 provenance strings flagged internal + 5 web-verified candidates whose
**existence** was verified this session — Milady Standard Barbering 7e &
Cosmetology 14e, Albers *Interaction of Color* Yale UP, Luximon *Handbook of
Footwear* Elsevier 2021, Golding 1902 treatise — content **not** inspected;
textile candidates remain unverified after a rate-limited search).

## 3. Domain research strategy (Task C, condensed)

- **KE5 Face**: terminology/proportion/styling-principle sources only;
  descriptive principles, never medical/diagnostic/attractiveness claims.
  Personal attributes stay Module 2; Prompt 60 quality gate applies.
- **KE6 Hair**: barbering/cosmetology education (Milady-class) for construction,
  length, texture/density feasibility, cutting/styling instruction;
  licensed-practitioner review mandatory for physical_requirement claims;
  never infer requirements from photos alone.
- **KE7 Beard/Grooming**: barbering education for construction/length/density/
  routines; fashion advice ≠ dermatology/medical guidance (boundary enforced).
- **KE8 Color**: color-theory canon (Albers-class) for relationships/contrast/
  harmony; personal-color/undertone claims need professional review + visual
  references that do not yet exist — unknown stays unknown.
- **KE9A Garments**: textile/construction references + manufacturer *technical*
  docs (marketing excluded as fit evidence); size conversion remains deferred
  functionality, not research output.
- **KE9B Footwear**: footwear engineering/construction references for
  sole/heel/construction; orthopedic/medical claims out of scope.
- **KE9C Accessories**: construction/material references; eyewear optical-fit
  claims remain unsupported by design.
- **KE10 Outfits**: composition-principle sources (styling education, design
  references); one photographed outfit proves nothing universal — formulas
  need generalizable conditions + Module 4 D6 for generation/ranking.
- **KE11 Aesthetics**: fashion-history/cultural scholarship; related ≠ alias;
  modernism/hip-hop remain unresolved pending semantic review (X8 carried).
- **KE12 Occasion**: dress-code/formality references with regional/cultural
  scoping; no universal dress code assumed; climate = KE12 conditions (X2).
- **KE13 Trends**: contracted D6/D7 sources only; search/media ≠ demand
  (DEC-038); freshness/geography/synthetic-exclusion mandatory; no live
  provider access in KE3.

## 4. Claim classification (Task D)

13 classes in `KE3_claim_evidence_requirements.csv`: the 10 observed FFO
claim_types (definition, observable_characteristic, construction,
physical_requirement, conditional_compatibility, practical_guidance,
styling_tendency, aesthetic_interpretation, historical_or_cultural,
market_observation) + 3 collection-only classes (material_claim,
identity_claim, subjective_judgment) flagged as having **no FFO claim_type
yet**. Each class carries source-quality floor, evidence requirement,
reviewer expertise, uncertainty to record, decision impact.

## 5. Evidence collection & quality (Tasks E–F)

Registry rules (KE2 `15_Evidence`): EV-#### per source; locator + section;
access date; limitations; many-claims→one-source. Support levels per claim:
direct / conditional / partial / contradictory / unsupported / unavailable /
scope-mismatch / outdated / secondary-only. Conflict handling: scope the
disagreement (hair type, construction, region, objective, maintenance
assumptions, era); record both positions + conditions; **never average
confidence scores**; subjective disagreement stays labeled subjective.
Uninspectable source → `unverified`, never cited as support.

## 6. AI-assisted workflow (Task G)

12-step workflow (assign → inspect identity → fields → sources → inspect
contents → extract → separate description/recommendation → claim-level
evidence → conditions/limits → workbook → UNKNOWNs explicit → submit R2/R3).
Prohibited: inventing facts/citations, AI-as-evidence, auto-approval,
opinion-as-fact, assumed fills, duplicate identities, lifecycle edits.
Reusable prompts: `KE3_AI_RESEARCH_PROMPT_LIBRARY.md` (not executed at scale).

## 7. Professional review (Tasks H–I)

Expertise matrix per domain (barber/hairstylist, color, garment/textile,
footwear, accessories, stylist, fashion history, occasion/culture, trend
methodology) in the pilot plan + claim requirements. **No reviewer is claimed
available** — register, qualifications and conflict-of-interest records are
KE3-proposed artifacts to be built with real humans before R3 operates.
Outcomes (collection-level, KE2 vocab to finalize): awaiting-review /
insufficient-evidence / requires-correction / requires-clarification /
conditionally-supported / supported-within-reviewed-scope / not-supported /
outside-expertise. Corrections preserve identity + prior version + reason +
affected claims/evidence + re-review scope; changed claims lose prior review.

## 8. Governance boundary (Task J)

Nine distinct stages (collection → technical validation → evidence assessment
→ professional review → content-bound usage decision → lifecycle decision →
release authorization → customer eligibility → runtime consumption), mapped
in `KE3_review_workflow.csv` R0–R7. Preserved: DEC-032 published-only,
DEC-033 null-confidence restrictions, DEC-034 qualitative rules, K15.3
receipt semantics (actor separation, content binding). Unresolved production
governance (unchanged): reviewer register, CODEOWNERS/branch protection,
CI provenance, trust-root/key management, anti-rollback/replay, authorized
release decisions. **A methodology document completes none of these.**

## 9. Visuals (Task K)

Full standard in `KE3_visual_collection_standard.md`: DEC-035 preserved;
original/licensed/professional/synthetic-illustration acquisition classes;
per-visual identity/view/provenance/accuracy + 4 separate permissions;
unknown ≠ authorized; public ≠ permitted; pilot-first ordering; no downloads
in KE3.

## 10. Priorities (Task L)

Essential decision-affecting claims (feasibility, conditional compatibility)
> practical constraints > completion of existing records > representative
entities > cross-domain relationships > descriptive enrichment. Review depth
scales with claim complexity × uncertainty × customer impact. Record count
is never the objective.

## 11. Pilot plan (Task N)

`KE3_pilot_research_review_plan.csv`: all 37 entries with claim types, source
categories, reviewer expertise, visual requirements, readiness. Baseline
preserved: 26 update-path candidates, 3×RG-01, 1×RG-02, 5×RG-03, 2×decision —
**none marked ingestion-ready**; RG-blocked rows carry their blockers openly.

## 12. Operating process & acceptance (Tasks O–P)

See `KE3_FOUNDER_OPERATING_GUIDE.md` (roles, batching: pilot-scale batches of
5–10 records with one reviewer pass each — small enough for founders to audit
support themselves; single-writer-per-sheet rule to avoid edit conflicts) and
`KE3_BATCH_ACCEPTANCE_CHECKLIST.md` (12 gates + hold/reject conditions; batch
acceptance ≠ release readiness; mapping to KE14–KE18 verification).

## 13. KE4 handoff (Task Q)

See `KE3_KE4_HANDOFF.md` + pre-ingestion architecture decision register.
All 12 RG gaps retained and classified; none resolved by unauthorized change.
