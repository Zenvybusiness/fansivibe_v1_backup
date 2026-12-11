# KE5.1 — Face Knowledge Foundation Report

Status: **prepared. Read-only investigation + documentation only. No research
collection executed, no staging, no corpus/schema/code change, no approvals, no
reviews, no publication, no branch or commit created.**

## A. Baseline verification (actual state)

| Check | Result |
|---|---|
| Repository | `C:\Users\user\Desktop\fansiv2\fansivibe_v1_backup` |
| Git branch / HEAD | `main` / `20b433c` ("module 3"; commits the Module 4 D0 docs + CURRENT_STATE) |
| Working tree | clean at start; no untracked changes |
| Branches | `main`, `backup-before-sync`, `origin/main`; **no `knowledge-expansion` or `module4-decision-engine` branch exists** |
| Corpus | 489 documents: 66 published / 9 reviewed / 414 draft |
| Claims / schemas | 431 claims (196 documents carry claims); 28 schemas |
| Doc types | term 222, rule 194, relationship 62, alias 11 |
| Full digest | `6836d8e7ac7ea78615930631030bc3f533e770b1a2afcc81993f45ec21fc9b98` — **verified matching** |
| Published digest | `88bbc3eaf39acd884c823d75912418d4fed3846ae1b9eb6054661c2bee3e8083` — **verified matching** |
| Staged batches (KP6) | 5 batches / 28 unique docs / manifest `e6319031…`; 62 claims (40 attached + 22 held); all still staged, none applied |
| Reviews / releases | 0 claim reviews, 0 findings improved, 0 release authorizations |

Verification was performed with the backend corpus loader (`load_documents()`,
`content_digest()`), not assumed from reports.

## B. Coordination and Git state

- The KP6 coordination guide recommended branching before parallel work; that
  branch was **not created**. Current shared checkpoint is `main` at `20b433c`,
  containing the Module 4 D0 documentation. This is recorded, not changed.
- No Git mutation of any kind was performed (no commit, branch, merge, reset,
  stash, clean, push).
- No production code, schema, evaluator, importer, corpus, test or Flutter file
  was modified.
- Module 4 owns decision implementation; Module 2 owns personal appearance;
  Module 3 owns reusable knowledge. This work is Module 3 documentation only.

## C. Scope and non-goals

**In scope:** face/general-appearance knowledge coverage across 12 subjects;
existing face knowledge inventory; User Model crosswalk; representation and
importer assessment; anchor reconciliation; evidence/review and visual
requirements; collection assignments; first-batch plan; Module 4 handoff list;
remaining decisions.

**Out of scope and untouched:** KE5.2 research, new knowledge collection,
staging, new identities, schema/entity changes, visual assets, Module 4
implementation, reviews, eligibility/publication, deployment, dependencies.

## D. Subject coverage matrix

Twelve subjects were assessed (full evidence in
`KE5_1_SUBJECT_COVERAGE_MATRIX.csv`). Coverage is graded by reusable descriptive
knowledge, not by counting entities.

| ID | Subject | Coverage | Core finding |
|---|---|---|---|
| S01 | Face shape | Missing (reusable); UM input covered | 6 canonical UM values exist; no reusable descriptive definitions; suitability claims held |
| S02 | Face proportions | Missing (reusable); UM experimental | Only experimental proxies/thirds; no observation vocabulary |
| S03 | Face width/length | Missing (reusable); UM experimental | Ratio + capture suitability only; no validated protocol |
| S04 | Forehead | Partial — embedded | Fringe/brow/general-grooming rules exist; UM public projection may omit forehead dict values |
| S05 | Jawline/chin | Partial — embedded | Beard edge/volume/outline/neckline rules; face_relationships path supported but untested |
| S06 | Cheekbones | Missing (reusable) | Only cheek coverage in beard constructions; no cheekbone observation knowledge |
| S07 | Facial landmarks | Partial — embedded | 4 eyewear rules (bridge/lens/rim), moustache lip-edge rule, fringe-rim overlap |
| S08 | Facial symmetry | Missing (reusable); UM experimental | Experimental midline proxy only; no descriptive knowledge |
| S09 | Skin | Partial — thin / collection-only | 12-tone UM input + comfort guidance + color undertone relations; no skin-appearance vocabulary, no skin entity |
| S10 | Hair relative to face | Partial — embedded, unreviewed | 22 terms / 76 rules / 80 claims; fringe/hairline/growth lack dedicated props |
| S11 | Facial hair | Partial — embedded, unreviewed | 38 terms / 29 rules / 148 claims; face suitability held; face relationships partly staged |
| S12 | Eyewear | Partial — thin | 4 draft rules / 4 claims; 1 published sunglasses term with 0 claims; minimal schema |

**This does not equate the absence of standalone face entities with the absence
of facial knowledge.** Facial knowledge exists, distributed across 172
appearance records and 238 claims; what is missing is a dedicated representation,
reviewed descriptive foundations for several subjects, and reviewed evidence.

## E. Existing face knowledge inventory

`KE5_1_EXISTING_FACE_KNOWLEDGE_REGISTER.csv` — **172 records / 238 claims**:

| Domain | Terms | Rules | Claims |
|---|---|---|---|
| Hairstyle (KE6) | 22 | 76 | 80 |
| Beard/Grooming (KE7) | 38 | 29 | 148 |
| Accessories/Eyewear (KE9C) | 1 | 5 | 9 |
| Adjacent facial-zone rule | 0 | 1 | 1 |

- Status: 171 draft, 1 published (`term-wayfarer-sunglasses`, 0 claims).
- Claim support across the register: **130 supported / 103 limited / 5 unknown**.
- Corpus-wide, **200 of 431 claims** mention a face/general-appearance term.
- K6 facial styling research adds 12 inspected sources and 14 draft records
  (six stored claims) outside the runtime corpus; it was not promoted.
- Long-standing gaps confirmed: no face entity (RG-01), no fringe/growth/zone
  props (RG-06), no skin appearance entity, minimal accessory schema, no
  reviewed claims.

## F. User Model ↔ knowledge crosswalk

`KE5_1_USER_MODEL_KNOWLEDGE_CROSSWALK.csv` — 14 rows covering all 12 subjects
plus history and guest availability.

Key facts:

- Module 2 is the sole owner of the 8-subject `SharedFacialProfile`
  (`backend/app/domain/facial_profile.py`) and the 6 scalars
  (`backend/app/domain/style_scalars.py`): face shape (6 values), skin tone
  (12-tone scale), hair type/density, body type, style type.
- Subjects carry status (`confirmed/estimated/inferred/unknown/
  insufficient_evidence/outdated`), provenance, confidence, evidence quality,
  limitations and experimental flags.
- Public wire projection intentionally removes raw measurements/evidence and
  some ratio fields; forehead dict values are not projected. Knowledge must not
  require fields that the contract may omit.
- Module 3 must never write to the User Model, store knowledge-derived personal
  attributes, or use history/observations. `FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED`
  stays `false`; no raw photo persistence.
- Facial-hair style/density is request-local preference, not a durable UM
  facial-hair record; eyewear has no fit/geometry UM fields.
- Guests/missing data must keep `unknown`; knowledge must stand without UM data.

## G. Representation and importer assessment

`KE5_1_REPRESENTATION_AND_MAPPING_MATRIX.csv` — 28 rows. Summary:

- **Supported now (tested):** hair/beard construction, current length, texture,
  volume; rule when/effect updates (tested on `rule-beard-edge-boundaries`);
  evidence attachment to rules; term payload patch; claim drafts attach to a
  same-batch target proposal.
- **Supported but untested (dry-run first):** target length, density
  compatibility, beard density/growth, beard length, rule `hairline_notes`.
- **Held (representation insufficient):** fringe, growth direction,
  top/side/back zones, styling effort/products, barber instructions, beard
  face-condition props, eyewear frame/rim/bridge geometry (RG-06); accessory
  payload is only subcategory/use_case/material/formality.
- **Collection-only:** face `um_attribute_ref`, proportions/symmetry
  descriptions, skin appearance, beard `record_class` (RG-07), principles as
  references, visual metadata.
- **Excluded:** suitability-for-person (Module 4 D2), new face entity now
  (AD-1), market/trend and mind/health inference.
- Importer nuance: `apply_claims_csv` attaches claims only to documents present
  as proposals in the same batch; published targets are staged as draft-only
  proposals, never edited in place (KP2.3 warnings). No importer change needed.

## H. Anchor-beard reconciliation

See `KE5_1_ANCHOR_BEARD_RECONCILIATION_PLAN.md`.

Facts: `term-grooming-anchor-beard` draft v1; batch
`ca001a24e54c78b3`/`KP3-D4` stages construction + profile; attached provisional
`draft-b3-c6`; held unsupported suitability `B3-C7`; KP5 `PILOT-01` held for
overlap; base binding `e6319031…`. The plan preserves the staged payload,
re-declares the construction claim with its evidence, adds only descriptive
jaw/cheek/neck claims in a single merged proposal, keeps held claims held, and
requires a dry-run against the current full digest. It creates no competing
proposal and deletes nothing. Caesar/balbo (KP5 Group B `4a47eb0c50985288`) are
recognized as the same pattern and deferred (`KE5-A11`).

## I. Evidence and review requirements

`KE5_1_EVIDENCE_AND_REVIEW_REQUIREMENTS.csv` — 12 requirements, aligned to the
KE3 claim classes:

- Face/visible-zone claims: ≥1 professional/reference source or inspected
  visual with provenance; explicit visible zone, comparison, head position,
  lighting; unknown when out of view.
- Proportion/symmetry: only with an explicit measurement protocol; otherwise
  collection-only.
- Construction/relationship: primary technical source with section locator;
  variant scope recorded.
- Conditional compatibility: ≥2 independent sources or 1 professional +
  practitioner; conditions must be data, not prose.
- No suitability, attractiveness, health, ethnicity, weight, age or personality
  claims; skin is appearance/self-reported comfort only.
- Review: no reviewer register exists; all claims stay draft and non-eligible;
  spreadsheet review values are never authoritative (AD-7).

## J. Visual requirements

`KE5_1_VISUAL_REQUIREMENTS.csv` — 13 visual units (one per subject plus anchor).

- Purpose is illustration of visible conditions, never attractiveness proof.
- Minimum front (+ 3/4/side, + back for hair; detail for jaw, bridge, hairline).
- Acquisition order: original → authorized professional → licensed → catalog
  with reuse rights → labeled synthetic; public access is not permission.
- Four separate permissions (internal_reference, commercial, publication,
  training); unknown = not authorized.
- No images were collected, downloaded, scraped or generated in KE5.1; the
  VisualManifest/rights conversion remains open (DEC-035).

## K. Collection assignments

`KE5_1_COLLECTION_ASSIGNMENTS.csv` — 16 assignments (KE5-A01…A16):
collection-only face vocabulary; linked rule/term completions; anchor
reconciliation; caesar/balbo deferral; jaw-neck; skin boundary; visuals
deferral; suitability/identity exclusions. Each row carries target docs, claim
types, representation path, minimum sources, disposition, priority, first-batch
flag, prerequisites and prohibited content.

## L. First collection batch

See `KE5_1_FIRST_COLLECTION_BATCH.md` — **7 assignments, 12 proposal targets,
3 collection-only**. No new identities, no schema changes, no suitability
content, no visual work, no reviews. Batch ID is computed by the importer at
staging time. Anchor is the only reconciled overlap in this batch.

## M. Module 4 knowledge handoff

See `KE5_1_MODULE4_KNOWLEDGE_HANDOFF.md`. Module 4 may use read-only UM
attributes and draft conditional rule text with explicit uncertainty; it must
not consume staged proposals as production knowledge, expect a face entity, or
expect Module 3 to supply suitability. Suitability/compatibility/ranking belong
to Module 4 D2/D4/D6/D7.

## N. Remaining decisions and blockers

See `KE5_1_REMAINING_DECISIONS.md` (K5-D1…D14). Principal blockers:

1. Linked-completion route approval (AD-1 / KP4 R1).
2. RG-06 attribute-detail decision (fringe/growth/zones/eyewear geometry).
3. Anchor reconciliation approval; caesar/balbo follow-up.
4. Reviewer register and professional review capacity (absent).
5. Visual rights policy + VisualManifest conversion (open).
6. X1 standalone face retrieval (deferred; not needed now).
7. X3 beard record class; identity governance for later cycles; skin boundary;
   proportions protocol; published-record claim policy.

Other published constraints preserved: guidance gates `None`, Flutter
factories `null`, `trendingRepository` uninjected, `DEMAND_SIGNAL_AVAILABLE=
False`, `FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED=False`, K7 internal-only, no
TrustAnchor/receipt bundle, migration baseline `0042`, K15.4R deferred.

## O. Readiness statement

The face knowledge foundation is **mapped, not expanded**. Existing facial
knowledge is real but distributed and unreviewed; representation is constrained
to linked completions and claim text until X1/RG-06 decisions; the first batch
is prepared and safe (no identities, no schema, no eligibility). KE5.1 stops
before KE5.2 research, Module 4 implementation and KE6/KE7 work, as required.

Validation performed: all CSVs parse (172/12/14/28/12/13/16 rows); authoritative
corpus untouched (489 docs; both digests verified before work); no production
diff; `git diff --check` clean; no test run needed (documentation only).
