# KE6.1 execution handoff

## Inventory and priority

The current corpus has 22 hair terms across seven represented families, all draft. Thirteen are standalone hairstyle entries, eight have exact named-variation pins, and Uniform buzz is a supporting family term. Seven standalone entries have no explicit catalog classification in their payload and remain recorded as such. There are no authoritative alias records or explicit relationship documents targeting these terms. The inventory distinguishes parent pins and profile rule/claim references from relationship documents. Caesar has a direct preserved staged update. Ten profiles cite at least one rule with a selected staged update. The inventory lists those links separately from direct staged term updates. The A10 shag/long-layers draft is relevant comparative material and supplies no allocation authority.

KE1's proposed target was 100 hairstyle identities and quoted 22 raw hair terms. K7.8B supplies a separate 100-candidate planning inventory covering 12 families. After reconciliation those 100 rows contain 13 existing standalone enrichments, eight existing variant enrichments, four terminology checks, ten provisional independent identity proposals, three supporting techniques, 42 representation or evidence holds and 20 excluded or lower-priority entries. The supporting buzz term adds a 101st reconciliation row. The planning inventory does not justify minting another 78 identities. The earlier `hair-long-layered` proposal remains held under PILOT-08/K5-D12 pending KE6 evidence and separate allocation approval.

The research register supplies four eight-item batches. R01 covers short construction and existing parent/variant boundaries. R02 covers existing short and crop/fringe distinctions, including preserved Caesar evidence. R03 covers lifted, parted, swept, natural texture and pixie candidates. R04 covers bobs, long layers, braids, twists and anchored arrangements. Each row has existing material, evidence gaps, conditions, relationship checks and an expected disposition. Begin with R01 after research authorization. Inspect professional construction sources with exact locators and independent corroboration for decision-affecting claims. Follow the KE3 evidence and review workflow. Reuse established source leads from K7.8B while keeping comparative citations in their original scope.

## Workbook and claim routing

Use a working copy of `docs/validation/knowledge_expansion/ke2/Fansivibe_Knowledge_Master.xlsx`. Key sheets are `02_Hairstyles`, `14_Relationships`, and `15_Evidence`. Field names below were checked against its actual headers and against the planner.

| Route | Fields and exact behavior |
| --- | --- |
| Structured term inputs | `display_name` maps to name and supplies style for an exact governed create. Existing canonical names remain stable. `construction` maps to construction notes and is required on create. `current_length_req`, `texture_compat` and `volume_distribution` map to length, texture and volume respectively. These are text mappings and supply no numeric feasibility standards. |
| Exact identity inputs | `collection_record_id`, `operation`, `existing_canonical_id`, `existing_version`, `proposed_new_identity`, `domain`, and `record_type` identify the row and route. Governed profile family and exact parent scope come from the approved allocation. Leave workbook `variant_of` blank in this governed path. Workbook `aliases` must match approved reservations on create and confer no alias-write authority. |
| Supported claims | Use the claims CSV fields `collection_claim_ref`, `target_doc_id`, `claim_type`, `statement`, `support`, `evidence_ids`, `conditions`, `limitations`, `uncertainty`, `disposition`. Use supported, scoped and locator-bearing statements for applicable maintenance, fringe, dry reach, direction, products or transformations. Keep claim-level evidence distinct from new structured fields. |
| Evidence and relationships | `15_Evidence` uses `evidence_id`, `source_title`, `author_org`, `source_type`, `publication_info`, `locator`, `accessed_section`, `linked_claims`, `evidence_relationship`, `limitations`, and `claim_role`. On `14_Relationships` use `subject_ref`, `rel_type`, and `object_ref` for an exact scoped edge. The governed planner requires populated edge conditions in an attached claim and holds a populated relationship-sheet `conditions` value. |
| Collection context | Use `notes_unresolved` and workflow fields for open issues. `description`, `family`, `related_records`, `maintenance` and `adaptations_limitations` are not reliable structured writes in the current guarded hair path. Record essential content in the supported claim route and preserve original intake. `17_Review` supplies collection metadata, with no approval effect. Visual work is excluded. |
| Holds and representation decisions | Do not populate structured `top_side_back`, `fringe`, `growth_direction`, `styling_effort`, `styling_products` or `barber_instructions` for guarded intake. `target_length`, `density_compat` and `hairline_notes` produce no persisted structured hair fields. A separate decision is needed for schema or profile extensions, standalone rule or alias records, and any unsupported semantics. |

## Executable preparation and future staging

The current legacy CLI supports read-only preparation. Use these commands with an approved working location for reports. Real create rows can hold at the legacy identity gate, which is expected.

```powershell
python backend/scripts/knowledge_ingest.py --emit-base-manifest <workdir>/base.json
python backend/scripts/knowledge_ingest.py <workdir>/working.xlsx --base-manifest <workdir>/base.json --claims-csv <workdir>/claims.csv --report <workdir>/legacy-plan.json
```

After the separate operational decision, provision and test the protected Windows bootstrap, verified operator token and actual staging root. Publish the applicable signed registry/grant and approved exact allocations. The narrow launcher described in GG3_OPERATIONAL_ACTIVATION_READINESS.md must then expose an authority-checked dry run and explicit governed commit. The current fixture function is `protected_staging.run_locked_fixture`. No real guarded CLI invocation is installed, and the legacy `--stage` flag is outside the real governed workflow.

For the first authorized ingestion, start with the reviewed R01 workbook and claims. Select the applicable grant through the authenticated launcher, load the full base and only the approved allocation or update scopes, run the guarded dry plan and resolve all essential holds. Commit as an isolated draft using the same bound plan, repeat the request for verified retry, and inspect the signed commit plus audit history. Compare Views A/B/C. Pass exact document/revision/digest, claim/source locators, exclusions, and intended retrieval scenarios to Module 4. Professional review and release stay separate.
