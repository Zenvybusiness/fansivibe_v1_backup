# Fansivibe global operating standard

**GG1 · 2026-12-10 · Proposed operating standard.** The founder communicated that both founders confirmed the six strategic directions below. Accepted repository decisions retain authority. Individual decisions, scopes, schema changes, identity creation, promotions and production operations still require their applicable approvals. The [approval register](FANSIVIBE_GLOBAL_DECISION_APPROVAL_REGISTER.md) records this distinction.

1. Reuse existing architecture and extend it when justified.
2. Enrich existing canonical records and avoid duplicating knowledge.
3. Establish reusable staging authorization with a separate production release.
4. Keep general fashion knowledge in Module 3 and personalized decisions in Module 4.
5. Preserve unsupported information and maintain a separate visual knowledge track.
6. Establish a reusable governed create/update mechanism for canonical identities.

## G01 · Module ownership

| Module | Authoritative responsibility | Permitted reads, writes and correction owner |
|---|---|---|
| 1 | Customer application, interactions, input, results and feedback capture | Reads public owner and decision contracts. Sends validated edits or feedback through authorized APIs. Owns UX corrections. |
| 2 | Personal appearance, goals, preferences, lifestyle, context, evidence, history, corrections and behavioral learning | Reads authorized personal data. Writes through owner-scoped audited paths. Owns personal corrections, consent, retention and deletion. |
| 3 | General fashion identities, attributes, principles, rules, relationships, evidence and visual knowledge | Reads approved sources and non-personal quality summaries. Changes canonical knowledge through governed proposals. Owns factual and visual correction. Personal observations and personalized results stay out of general facts. |
| 4 | Personalized feasibility, compatibility, filtering, scoring, ranking, recommendations and explanations | Reads typed Module 2 context and purpose-eligible Module 3 projections. Writes decision outputs and traces through its own contracts. Owns recommendation corrections. |
| 5 | Cross-module quality, regression, issue classification and customer outcome assessment | Reads authorized scenarios, traces and minimized outcomes. Owns evaluation results and routes defects to the authoritative owner. |

Independent work stays within an accepted owner boundary, contract and approved scope. Both founders and the relevant owners must approve changes to shared schemas, identity policy, knowledge-to-decision contracts, recommendation eligibility and coordinated release scope. Privacy, professional review and production authority remain separate responsibilities. Existing repository rules govern Git and integration coordination.

## G02 · Representation

Identify the missing meaning and inspect existing terms, claims, rules, relationships and mappings. Record meaning lost, the Module 4 dependency and whether an existing representation preserves the claim. Keep unsupported content in collection-only fields or use claim-only representation where the existing contract permits it. Extend shared representation only after approved need, migration or compatibility plan, importer and consumer tests, and privacy review where applicable. Use the [gap register](FANSIVIBE_GLOBAL_IMPLEMENTATION_AND_GAP_REGISTER.csv) alongside the KE2 and KE4 gap records.

## G03 · Canonical identity

Resolve exact canonical names, approved aliases, synonyms and family/variant relationships before proposing any ID. Search authoritative identities, retired/replaced identities, aliases and all active staged/candidate batches. Use existing identity for enrichment and fix contradictory proposals before staging. Keep proposed names as labels until an authorized assignment allocates stable canonical and document IDs. Preserve family and variant meaning, prior-version links and stable downstream references. A replacement needs an explicit compatibility plan, deprecation or alias decision and historical resolution. See identity readiness in the [handoff](FANSIVIBE_GG1_EXECUTION_HANDOFF.md).

The KE4 importer permits create proposals only for synthetic/test-prefixed identities, including grouped entries where implemented. Existing-record updates are base-bound. GG3 must supply real-ID assignment, cross-batch controls and operational history. The current source is [excel_import.py](../../../backend/app/data/ffo/excel_import.py).

## G04 · Collection

Follow the [domain execution standard](FANSIVIBE_DOMAIN_EXECUTION_STANDARD.md). Preserve the Master Excel template, exact KE3 claim/evidence contract and KE4 mapping rules. Manual, assisted and hybrid routes all need source inspection and scoped acceptance.

## G05 · Evidence quality

Inspect original sources and record source identity, URL or identifier, exact locator, access date, provenance, conditions, exceptions, limitations and uncertainty. Identify copied or correlated sources before claiming independent corroboration. Record support as supported, limited or unknown under existing rules. Mark essential versus optional claims and keep conflicting or unsupported interpretations held. Set freshness and review triggers by claim and domain, including source change and time-sensitive relevance. Use qualified reviewers within credentialed scope for required promotion or use. Importer success establishes technical validity. AI-assisted extraction does not establish accuracy or professional approval.

## G06 · Maturity and lifecycle

Record collection → technical validation → isolated staged draft → internal retrieval → professional review → publication → authorized purpose → actual consumption → demonstrated impact as distinct maturity checkpoints. These are operational labels. Use only the existing FFO enums. [DEC-032–036](../../../DECISIONS.md) govern published-only customer evidence, unknown numerical confidence, fixture-only qualitative ranking, visual permissions and purpose-scoped synthetic admission. [DEC-037–038](../../../DECISIONS.md) retain foundation-first sequencing and trend semantic ownership. Ordinary draft staging can precede professional review under existing accepted rules. Publication, usage and production release remain separate gates. Unreviewed drafts remain ineligible for customer and ranked evidence paths.

## G07 · Routine staging authorization

Propose a **scope-bound grant within listed domains**, with exact mapping, operation, identity classes, responsible owner, validity period and revocation. The procedure and conditional founder wording are in the [approval register](FANSIVIBE_GLOBAL_DECISION_APPROVAL_REGISTER.md). GG1 does not activate the grant.

## G08 · Evolution and reconciliation

For enrichment, corrections, evidence replacements and conflicts, use an exact prior version and digest. Keep original staging artifacts immutable and map replacements to the same stable identity. The KE5 anchor candidate preserves its construction and prior evidence, while Caesar and Balbo retain their existing Group B history. Do not count the reconciled proposal twice. Existing base-binding, staging reports and historical lookup support traceability. Durable version archives, release rollback authority and service targets require operational implementation. A future rollback should record the withdrawn release, compatible replacement and affected decisions, then verify withdrawal propagation.

## G09 · Visual governance

Run a separate visual track under DEC-035 and the KE3 VisualManifest contract. Bind assets to exact identities and variants. Check construction, angles, annotations and consistent representation. Prefer rights-cleared professional or commissioned original photos. Where authorized, reference-guided synthetic illustrations require explicit synthetic provenance and construction review. Record storage and manifest bindings and separate internal, commercial, publication and training permissions. Online availability grants none of those rights. Hold missing rights or unsupported renderings.

## G10 · Module integration and consumption

Module 2 supplies authorized, typed personal context with provenance and explicit unknowns. Module 3 supplies scoped resolved identities, structured attributes, applicability, evidence, limitations and lifecycle bindings. Module 4 owns conditional findings, eligibility-compatible decisions and executed explanation refs. Route feedback via G11. Use the [D0–D8 architecture](../module4/d0/D0_D1_TO_D8_IMPLEMENTATION_ROADMAP.md) and the [five-cycle roadmap](../knowledge_expansion/pilot/kp6/KP6_FIVE_CYCLE_PARALLEL_EXECUTION_ROADMAP.md). Compare identical inputs across authoritative view A, candidate view B and restored view C with exact field reads and output diffs. Apply strict R1 meaningful finding change, R2 lifecycle/customer-output finding change, R3 proven read without finding change, R4 retrieval without proven evaluator read, R5 unconsumed payload, R6 no retrieval, R7 no artifact and R8 blocked or excluded. Preserve historical classifications and explicitly qualify in-memory-only results.

## G11 · Quality and feedback

Route wrong personal attributes to M2, wrong fashion facts to M3, wrong recommendations to M4, wrong imagery to M3 visual review, poor interactions to M1 and cross-module regressions to M5 with the responsible owner. Track coverage against scoped targets, evidence completeness and reviewed accuracy samples, unsupported representation rate, exact retrieval, proven consumption, feasibility and relevance, explanation traceability, consented feedback and cross-module consistency. Report denominators, unknowns and regression examples. Keep popularity and preferences out of factual knowledge. Changes to decision policy need review and controlled release. Minimize personal data and apply consent, owner access, retention, correction and deletion policies.

## G12 · Long-term operations

Use the [phased roadmap](FANSIVIBE_PRELAUNCH_AND_POSTLAUNCH_ROADMAP.md). Current operations reuse existing developer tools and isolated staging. Repeatable authorized review, release and quality verification are pre-launch work. Production monitoring, correction, freshness and rollback belong to the authorized post-launch operating process.

## Repository reference points

- [Data ownership](../../architecture/DATA_OWNERSHIP.md) and [Module 2 closure](../MODULE2_USER_MODEL_FINAL_CLOSURE.md) govern personal information.
- [Knowledge architecture](../../backend/KNOWLEDGE_ARCHITECTURE.md) and [KP6 Module 3 handoff](../knowledge_expansion/pilot/kp6/KP6_MODULE3_KNOWLEDGE_EXPANSION_HANDOFF.md) govern knowledge interfaces.
- [Module 4 architecture](../../backend/DECISION_ENGINE_ARCHITECTURE.md), [D1 handoff](../module4/d0/D0_D1_EXECUTION_HANDOFF.md) and [KP6 Module 4 handoff](../knowledge_expansion/pilot/kp6/KP6_MODULE4_DECISION_ENGINE_HANDOFF.md) govern decision integration.
- [KP6 shared closure](../knowledge_expansion/pilot/kp6/KP6_FINAL_SHARED_FOUNDATION_CLOSURE.md) and [KE5 closure](../knowledge_expansion/ke5/KE5_FINAL_CLOSURE_REPORT.md) record the pilot findings and current hold states.
