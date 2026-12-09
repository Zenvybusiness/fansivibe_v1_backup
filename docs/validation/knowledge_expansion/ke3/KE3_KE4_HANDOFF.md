# KE3 → KE4 Handoff

KE4 (ingestion pipeline) receives from KE2+KE3 — exactly:

**Inputs**: `Fansivibe_Knowledge_Master.xlsx` (20 sheets; shared 19 fields +
144-field dictionary with types/vocab/validation per field); field→FFO mapping
register (42 direct / 16 linked / 19 transform / 60 insufficient / 7
collection-only); controlled vocabularies (31 rows; SOURCE_TYPES enum to be
copied verbatim from `corpus.py` at build time); evidence registry conventions
(EV-####, locator+section, access date, limitations, support levels);
claim-linking conventions (`doc_id#claim_id`, essential/supporting role);
review workflow metadata (R0–R7; REV-#### records are workflow artifacts,
never approval receipts); visual metadata (VIS-####, 4 permission axes);
identity/versioning conventions (create/update ops, proposed identities never
canonical until KE4+governance assign, existing_version guard); UNKNOWN/N-A
semantics (UNKNOWN≠blank≠N-A; permission-unknown≠authorized); batch acceptance
criteria (`KE3_BATCH_ACCEPTANCE_CHECKLIST.md`); pilot research plans (37).

**Representation blockers KE4 must not silently resolve** (12 RG gaps retained):
RG-01 face entity · RG-02 palette entity · RG-03 outfit-formula record ·
RG-04 occasion-scenario record · RG-05 visual metadata path · RG-06 domain
attribute detail paths · RG-07 beard/activity kind split · RG-08 principle
doc_type · RG-09 evidence registry fields · RG-10 review metadata ·
RG-11 modernism/hip-hop identity · RG-12 climate mapping (resolved by X2;
schema-supported, KE4 links only).

**Pre-ingestion architecture decision register** (approve before KE4 build):

| # | Decision | Options | Needed by |
|---|---|---|---|
| AD-1 | Face representation (RG-01/X1) | linked attributes on existing records vs new characteristic entity (schema proposal) | KE4 face ingestion |
| AD-2 | Palette record type (RG-02/X4) | term with member refs vs new doc_type | KE4 palette ingestion |
| AD-3 | Outfit formula record (RG-03/X5) | rule-derived formula entity vs rule-only collection | KE4 outfit ingestion |
| AD-4 | Scenario record (RG-04/X6) | occasion term subtype vs separate class | KE4 occasion ingestion |
| AD-5 | Principle doc_type (RG-08) | new doc_type vs principle-in-rule payload | KE4 principles |
| AD-6 | Evidence registry persistence (RG-09) | KE4-side registry store vs claim-embedded only | KE4 evidence transform |
| AD-7 | Review metadata store (RG-10) | KE4-side workflow store vs governance-only receipts (K15.3) | KE4 review import |
| AD-8 | modernism/hip-hop (RG-11/X8) | create entities vs EXTERNAL refs permanent | KE4 relationships |

Classification: AD-2/AD-3/AD-5 = existing schema extension proposals
(architecture approval required); AD-1/AD-4 = linked-record representation
candidates; AD-6/AD-7 = collection-only metadata landing zones; AD-8 =
identity decision. **KE4 implements none of these without recorded approval.**

**KE4 must reject**: fabricated citations, AI-as-evidence rows, status-based
eligibility claims, duplicate canonical creation, RG-blocked rows presented
as ingestion-ready, any row lacking claim-level evidence links.
