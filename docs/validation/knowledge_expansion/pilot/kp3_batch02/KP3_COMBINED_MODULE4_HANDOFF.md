# KP3 Combined Module 4 Handoff (Batch 01 + Batch 02)

Deduplicated consumption gaps from both batches (no new Module 4 functionality
implemented). All items are **consumption** gaps; knowledge is collected & staged.

| # | Gap (deduped) | Domains/fields | Records | Current retrieval | Evaluator limitation | Module 4 package | Prerequisite | Acceptance scenario | Restrictions |
|---|---|---|---|---|---|---|---|---|---|
| M4-1 | Garment construction detail unused | construction_notes, sleeve, neckline, length | dark-denim-jeans, jacket, fitted-top, coat, blouse | garment_access identity payload | K10 never reads these payload keys | D3 Fashion intelligence | D1 typed context; evaluator input contract | Identical outfit with/without construction yields a changed, explained layering/garment finding (no size claims) | Draft/unreviewed knowledge; no customer eligibility |
| M4-2 | Hair payload unused by K7 | texture, volume, length | hair-buzz | corpus resolver | K7 pilot uses code constants | D2 Appearance intelligence + D3 | K7.7B.3 adapter resumption | hair-buzz KNOWN vs UNKNOWN volume yields distinct feasibility wording | Internal-only K7 |
| M4-3 | Footwear payload unused | sole_type, comfort | chelsea-boots | K11 subtype resolution | resolve_footwear_concept ignores term payload | D3 | footwear evaluator input contract | sole_type changes a practical finding without medical claims | Reviewed evidence needed |
| M4-4 | Claim evidence not consumed by explanations | 21 attached draft claims (all domains) | 14 records | claim_reference (internal) | no explanation path reads term-level claims | D7 Explanation intelligence | claim review + claim-ID governance | Explanation cites the beige/tie claim when present, ranking unchanged | Unreviewed claims must not surface as facts |
| M4-5 | Occasion claims redundant for decisions | occasion claims | daily-work, commuting, date | K13 uses payload | payload already rich; claims add explanation only | D5 Contextual + D7 | D7 contract | Same dress findings, evidence-aware explanation | Cultural scope retained |
| M4-6 | Lifecycle-unsafe proposal mechanics | full-document draft replacements | all 14 staged | corpus status | replacing published docs with drafts changes retrieval | D8 Shared decision quality | proposal-channel design (additive claims/new draft versions) | Enrichment batch leaves published doc retrievable and stages additive proposals | Governance approval |

Not Module 4: accessory construction representation (RG-06 schema gap →
architecture decision), reviewer register (governance), evidence registry
persistence (AD-6), held universal claims (evidence), and customer eligibility
(governance/release).

## Batch 03 addendum (KP3.3) - no new gap category

- M4-1 (garment construction) extended: grooming `construction_notes` IS read by `grooming_access` (K8 access layer) yet produces no customer-facing finding -> D3 Fashion intelligence must define a beard-construction finding contract.
- M4-2/M4-3 evidence reinforced: hair construction and footwear sole/comfort changed in Batch 03 with identical evaluator outputs (R4 x10).
- M4-6 reconfirmed: loafers/white-sneakers published->draft demotion appears only in the isolated View B; View A retains 66 published (KP3.1R mechanism).
