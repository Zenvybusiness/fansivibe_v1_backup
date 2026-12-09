# KE4.0 — Representation Decisions AD-1…AD-8 and RG-01…RG-12

Each decision: evidence → options → recommendation → limitations → approval needed.
Full register: `KE4_0_representation_gap_resolution.csv`.

## AD-1 Face/appearance (RG-01) — linked completion, no entity

Evidence: no face `entity_kind` among 222 terms; face knowledge lives in
grooming/hair rule `when.*` inputs + Module 2 attributes. Options: (a) new
face entity type [rejected: duplicates UM, creates second appearance store];
(b) **recommended**: face rows ingest as *attribute completions* on existing
KE6/KE7 records (payload profile keys) + rule-condition refinements;
characteristics without UM inputs stay collection-only. Limits: no standalone
face-characteristic retrieval until a future schema decision. Approval: AD-1
(convention). Pilot: 3 face entries collectible, not entity-ingestible.

## AD-2 Palettes (RG-02) — rule-payload entries (existing precedent)

Evidence: `rule-color-palette-vocabulary` payload `palettes{}` holds 6 named
palettes (definition/requires/limitations/claim_id). **Recommended**: palette
= payload entry in a palette-vocabulary rule (update proposal), members by
canonical color refs — preserves component identities + conditions, zero new
types. Alternative (palette entity) rejected as unnecessary. Approval: AD-2
convention. Pilot palette unblocked.

## AD-3 Outfit formulas (RG-03) — rule-payload entries (existing precedent)

Evidence: `rule-k11-outfit-templates.payload.formulas[]` already defines
structured formulas (formula_id, roles[required/min/max/alternatives/
conditions]); `outfit_access.reusable_outfit_formulas()` consumes them;
`outfit.schema.json` provides term-level slots. 14 outfit rules classify as:
1 templates rule (formulas), 1 layering rule (layer_order/roles), 12
principle/compatibility rules — **not** 14 formulas. **Recommended**: formula
rows transform into `formulas[]` entries; compatibility rules stay rules.
Module 4 owns generation/ranking; K11 K9+K10 composition preserved. Approval:
AD-3 convention. Pilot formulas ×5 unblocked as payload entries.

## AD-4 Occasion scenarios (RG-04) — term completion + linked conditions

Evidence: occasion terms already carry practical payload keys
(dress_requirements, practical_requirements…); climate terms + rich
climate.schema exist (X2). **Recommended**: scenario = collection-level
grouping over an occasion term + condition refs; no scenario entity until
pilot proves retrieval need. Personal preferences/events/temporary context
stay Module 2/operational, never ingested as knowledge. Approval: AD-4.

## AD-5 Principles (RG-08) — no new doc_type

Evidence: principles already live as rule when/effect payloads (All 194 rules
share the shape). **Recommended**: 12_Principles rows ingest as rule
proposals; a distinct principle doc_type is unjustified duplication.
Approval: AD-5 convention.

## AD-6 Evidence registry (RG-09) — KE4-side sidecar

Evidence: claim evidence is inline `{kind, doc_id|reference, locator}`;
194 local targets contain cycles (6 back-edges) — registry must not become
authoritative corroboration. **Recommended**: EV registry persists as KE4
staging-sidecar metadata; transform emits standard evidence entries
(locator/title/section/support). Author/publication/role stay sidecar-only.
Importer never fetches URLs; uninspected sources stage as `unverified`.
Approval: AD-6 (sidecar location/format).

## AD-7 Review authority boundary (RG-10)

Evidence: `eligibility.py` is explicitly fixture-simulation (no production
verifier); K15.3 receipts are the only trust path; 0 claims carry review
metadata today. **Recommended hard boundary**: importer strips/ignores
workbook review_status/review_outcome/lifecycle values for eligibility
(warns `authority-claim-ignored`), carries them only as staging annotations;
`reviewed/approved/published/release-authorized` in a spreadsheet can never
set corpus status, confidence, or claim review fields. Approval: AD-7 (policy).

## AD-8 modernism / hip-hop (RG-11)

Evidence: `rel-minimalist-inspired-modernism` (INSPIRED_BY) and
`rel-streetwear-popularized-hiphop` (POPULARIZED_BY), both **reviewed**,
0 claims, objects absent from canonical terms; relationship contract admits
free object strings; `culture.schema.json` exists (region required).
Them as movements/cultures. Options: (a) **recommended**: collect culture-kind
term proposals for both (identity decision + evidence) via normal collection;
until then relationships validate-with-warning (EXTERNAL-flagged);
(b) permanent external refs — acceptable fallback. Never alias-fold, never
delete. Approval: AD-8 identity decision.

## RG resolution summary

Resolved via existing structures: RG-02 (payload), RG-03 (payload),
RG-05 (VisualManifest), RG-08 (rules), RG-12 (climate schema). Collection-only:
RG-07 (class field), RG-09 (sidecar), RG-10 (workflow). Needs narrow schema
extensions (itemized, §RG-06 in mapping CSV): waist_rise, garment volume,
collar split, heel split, hair zone/fringe/growth fields, care, effort/
products/barber fields, aesthetic characteristic props. Needs decisions:
RG-01 (AD-1), RG-04 (AD-4), RG-11 (AD-8). **No gap is "resolved" merely
because Excel holds the data** — each row in the resolution CSV states
importer behavior until its decision lands.
