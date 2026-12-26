# D03-R1.6 — Complete Technical Foundation Functional Architecture

Status: Founder approved (approval inferred from request for next Markdown file). Expected product definition only.

Governing architecture: D02-R1, D04-R1, D03-R1.1–R1.5. Preserve all approved UI/UX, navigation, placement, content and interactions. Android and iOS remain the target platforms. No implementation, migrations, provider replacement or infrastructure decisions authorized. Original D03 registry remains unverified; the 26 identifiers below are functional elaborations, not certified original registry entries.

## 1. Position and purpose

S20–S22 enable S01–S19 and cooperate with S23–S24. Customer tabs Home, Discover, Stylist, My Looks and Me activate S13–S15 and relevant domain/intelligence/outcome systems. Technical foundations provide durable information, communication and runtime execution; production foundations provide security and operations. This is a logical architecture, not a mandatory call sequence or microservice topology.

S05 owns wardrobe information; S20 persists it; S21 communicates it; S22 presents and restores the application session; M4 decides suitability and M5 validates. Technical objectives: integrity, durability, integration, responsiveness, reliability, synchronization, recoverability, extensibility, isolation and traceability.

## S20 — Data & Persistence

### 01. Purpose
Provide reliable authorized persistence and retrieval across sessions, devices and features.

### 02. Customer problem and contribution
Prevent forgotten preferences, lost looks, inconsistent progress and repeated acquisition.

### 03. Responsibility and boundaries
Own persistence mechanisms, retrieval, integrity, relationships, version support, media, lifecycle execution and recovery; not business meaning, suitability, publication, progress or privacy policy.

### 04. Inventory
- S20.01 — Customer data persistence
- S20.02 — Appearance and domain data persistence
- S20.03 — Fashion knowledge persistence
- S20.04 — Media and visual asset persistence
- S20.05 — Data retrieval and access
- S20.06 — Data validation and integrity
- S20.07 — Relationship and consistency management
- S20.08 — Data versioning and historical preservation
- S20.09 — Retention and deletion execution

### 05. Individual functionality

#### S20.01 — Customer data persistence

- **Input:** Authorized identity, profile, appearance, preference and intention operations from S01–S04.
- **Processing:** Validate request and customer scope; preserve relationships and commit eligible changes.
- **Output:** Durable customer information and accurate status.
- **Rule:** No competing customer records or independent reinterpretation.
- **Example:** Reuse confirmed hairstyle preference in later session.

#### S20.02 — Appearance and domain data persistence

- **Input:** Authorized wardrobe, catalogue, discovery, look, action, progress and outcome records.
- **Processing:** Persist domain representations and enforce integrity and ownership relationships.
- **Output:** Durable domain records.
- **Rule:** Saved external reference is not owned garment.
- **Example:** Outfit references three actual owned items.

#### S20.03 — Fashion knowledge persistence

- **Input:** Concepts, evidence, review metadata, lifecycle and versions.
- **Processing:** Preserve validated representations, canonical relationships and retrieval eligibility.
- **Output:** Versioned retrievable knowledge.
- **Rule:** Storage/indexing does not establish publication, rankability or customer-facing eligibility.
- **Example:** Draft hairstyle rule remains ineligible for unauthorized use.

#### S20.04 — Media and visual asset persistence

- **Input:** Authorized photos, wardrobe images, visuals and metadata.
- **Processing:** Maintain asset references, integrity, access restrictions and lifecycle.
- **Output:** Protected or appropriately authorized assets.
- **Rule:** Customer photos and licensed visuals have distinct controls.
- **Example:** Image associated with correct customer and garment.

#### S20.05 — Data retrieval and access

- **Input:** Authorized scope, filters, identity and consistency requirements.
- **Processing:** Retrieve relevant permitted records with availability and versions.
- **Output:** Authorized information.
- **Rule:** Missing, unavailable and unauthorized differ.
- **Example:** Retrieve available owned trousers.

#### S20.06 — Data validation and integrity

- **Input:** Create, update, import and relationship operations.
- **Processing:** Validate structure, required fields, identifiers, references and constraints.
- **Output:** Accepted operation or explicit failure.
- **Rule:** Technical validity is not factual accuracy.
- **Example:** Reject cross-account outfit relationship.

#### S20.07 — Relationship and consistency management

- **Input:** Related operations, concurrent changes and resource updates.
- **Processing:** Preserve required atomic effects, detect conflicts and coordinate invalidation.
- **Output:** Consistent records or recoverable conflict.
- **Rule:** No success if required related operation failed.
- **Example:** Revalidate selection when component unavailable.

#### S20.08 — Data versioning and historical preservation

- **Input:** Revisions, knowledge versions, corrections and decision references.
- **Processing:** Maintain current versions, history and traceability.
- **Output:** Version-aware information.
- **Rule:** No silent historical rewrite or unauthorized retention.
- **Example:** Preserve knowledge version used by recommendation.

#### S20.09 — Retention and deletion execution

- **Input:** Authorized deletion, retention policy and dependencies.
- **Processing:** Apply removal, retention and downstream invalidation across representations.
- **Output:** Verified status and unresolved scope.
- **Rule:** No complete deletion claim while required copies unresolved.
- **Example:** Remove eligible photo and invalidate cached access.

### 06. Required inputs

Authorized identity, owner, record, operation, expected version, relationships, validation, retention, operation identity and provenance; conditional on consequences.

### 07. Processing and technical rules

Lifecycle: acquisition → owner business validation and S20 technical validation → persistence → authorized retrieval → utilization → correction/invalidation → historical preservation → retention/deletion. Account authorization and owned-only availability require current authoritative checks; catalogue reads may use eligible fresh representations. Detect concurrent changes, e.g. device A changes availability while B selects older outfit.

### 08. Outputs

Persisted records, retrieval, status, versions, relationships, validation and lifecycle results. Example S05/U001/W001 V03→V04 unavailable, confirmed; affected looks and actions.

### 09. Ownership and lifecycle

Owners retain authority. Distinguish authoritative, historical, derived, cached, indexed, media reference and backup representations. Oxford concept S06, external visual S07, owned shirt S05, selected component S16 and wear evidence S19 are distinct.

### 10. Internal coordination

01–02 customer/domain; 03–04 knowledge/media; 05 retrieval; 06–07 integrity; 08 history; 09 lifecycle.

### 11. External dependencies

Domain owners, S21, S23 and S24; physical database, object storage, search and backup choices deferred.

### 12. Shared intelligence

M2 authorized context; M3 eligible knowledge; M4 inputs/results; M5 evidence and trace. Preserve publication gates, draft retrieval not rankable or customer-facing; no new authorization.

### 13. New and returning customers

Guest no fabricated account; registration creates authorized records; first item/save durable; returning and other devices retrieve current data; corrections update truth; deletion executes policy; account switch isolates.

### 14. Failure and recovery

Unavailable persistence no false save; invalid structure/relationship reject; conflict resolve; duplicate prevent; incomplete media accurate; stale index refresh/limit; missing history qualify; partial deletion track; unauthorized block; corruption isolate/recover.

### 15. Acceptance criteria

Demonstrate durable authorized persistence, integrity, versions, duplicate prevention, concurrency, media protection, knowledge lifecycle, correction propagation and verified deletion.

### 16. Extensibility and limitations

Extend information types and retrieval without competing ownership. No tables, columns, indexes, topology, isolation settings, vendors or retention periods finalized.

## S21 — Integration & Providers

### 01. Purpose
Provide controlled contract-based communication among systems and approved external capabilities.

### 02. Customer problem and contribution
Prevent individually working features from failing to coordinate resources, decisions and saves.

### 03. Responsibility and boundaries
Own interfaces, contracts, adapters, response handling, compatibility and dependency isolation; not task strategy, business data, decision algorithms or security policy.

### 04. Inventory
- S21.01 — Internal system communication
- S21.02 — Application API integration
- S21.03 — AI provider integration
- S21.04 — Visual provider integration
- S21.05 — Trend and contextual provider integration
- S21.06 — Provider adapters and capability abstraction
- S21.07 — Dependency failure and recovery management
- S21.08 — Integration contract and compatibility management

### 05. Individual functionality

#### S21.01 — Internal system communication

- **Input:** Authorized request, operation identity, context and contract.
- **Processing:** Preserve caller/customer scope, validate compatibility and return accurate result.
- **Output:** Structured internal result.
- **Rule:** No bypass of ownership or authorization.
- **Example:** M2 retrieves S05 resources.

#### S21.02 — Application API integration

- **Input:** Authorized application request, session and payload.
- **Processing:** Validate communication and coordinate backend capability.
- **Output:** Application-consumable result or failure.
- **Rule:** No success for failed authoritative operation.
- **Example:** Return confirmed saved look.

#### S21.03 — AI provider integration

- **Input:** Approved task, minimized context, capability and expected output.
- **Processing:** Invoke authorized capability, validate structure, preserve provenance and limitations.
- **Output:** Provider result for domain/intelligence validation.
- **Rule:** Provider output is not authoritative information or validated decision.
- **Example:** Vision observations for S05 review.

#### S21.04 — Visual provider integration

- **Input:** Approved retrieval scope and provider capability.
- **Processing:** Retrieve candidates, source metadata and restrictions.
- **Output:** Candidate references for S07.
- **Rule:** Retrieval does not grant usage rights.
- **Example:** Hairstyle candidates require eligibility checks.

#### S21.05 — Trend and contextual provider integration

- **Input:** Approved contextual request, scope and freshness.
- **Processing:** Retrieve available signals with source, timing and limitations.
- **Output:** Contextual information.
- **Rule:** No fabricated trends or live conditions.
- **Example:** S08 interprets available trend signal.

#### S21.06 — Provider adapters and capability abstraction

- **Input:** Standard capability request and approved configuration.
- **Processing:** Translate contracts without losing constraints or provenance.
- **Output:** Consistent capability result.
- **Rule:** Substitution preserves capability, privacy and quality.
- **Example:** Replace approved language capability without rewriting wardrobe.

#### S21.07 — Dependency failure and recovery management

- **Input:** Timeout, rate limit, invalid response or unknown status.
- **Processing:** Classify failure and apply bounded approved recovery.
- **Output:** Recovered result, fallback or controlled failure.
- **Rule:** No blind retry of non-repeatable operations or unauthorized fallback.
- **Example:** Recover retrieval without duplicate decisions.

#### S21.08 — Integration contract and compatibility management

- **Input:** Interface versions, capabilities, consumers and changes.
- **Processing:** Validate semantics and identify breaking changes.
- **Output:** Compatible version-aware communication.
- **Rule:** No silent change in success meaning.
- **Example:** Application interprets decision response correctly.

### 06. Required inputs

Caller, target, authorization, operation identity, task, input/output contracts, capability, privacy, deadline/budget and version.

### 07. Processing and technical rules

Communication: authorized caller → scope/compatibility/validation → internal capability or external adapter → result validation → responsible consumer. Categories: retrieval, command, change notification, long-running operation. Results: success, limited success, accepted not completed, validation failure, authorization failure, conflict, temporary unavailable, unknown completion, controlled failure. AI language interpretation/communication and vision observations remain subject to domain and M2–M5 validation.

### 08. Outputs

Structured responses, observations, availability, validation findings, failures, recovery and trace. Example possible navy collared shirt, material unknown, ownership not established, structurally valid, S05 validates.

### 09. Ownership and lifecycle

Integration configuration and necessary operation metadata only; no second customer database or uncontrolled prompt/photo repository. Protect credentials from mobile and customer responses.

### 10. Internal coordination

01–02 communication; 03–05 external capabilities; 06 adaptation; 07 recovery; 08 compatibility.

### 11. External dependencies

S13, S20, S22, S23, S24; approved AI, visual, contextual and infrastructure capabilities. No commerce, booking, payment or live inventory authorization.

### 12. Shared intelligence

M2 context, M3 knowledge, M4 decision capability, M5 limitations and evidence. Provider changes require quality/regression evaluation. Language S14; appearance S03; garment S05; knowledge S06/M3; visuals S07; trends S08; quality M5.

### 13. New and returning customers

Guest permitted capabilities; registration correct scope; appearance analysis relevant transfer; returning reuse; corrections current; account switch isolate; connectivity accurate status; provider outage independent features.

### 14. Failure and recovery

Timeout bounded; rate limit budget; invalid AI reject/reprocess; unsupported substitution block; visual fallback eligible existing; trend outage no fabrication; contract mismatch reject; lost response resolve; unauthorized transfer block; repeated failure isolate/escalate.

### 15. Acceptance criteria

Demonstrate authorized communication, compatible APIs, controlled providers, validated responses, failure semantics, bounded recovery, privacy, trace and isolation.

### 16. Extensibility and limitations

Extend approved providers without duplicate logic; no mandated gateway, microservices, broker, model router, REST or GraphQL.

## S22 — Application Runtime

### 01. Purpose
Maintain reliable execution on Android and iOS through navigation, sessions and interruptions.

### 02. Customer problem and contribution
Prevent lost state, stale displays, wrong navigation and duplicated operations.

### 03. Responsibility and boundaries
Own initialization, navigation execution, local state, hydration, session integration, network, cache and recovery; not navigation design, authoritative data, decision logic or unapproved background automation.

### 04. Inventory
- S22.01 — Application initialization
- S22.02 — Navigation runtime
- S22.03 — Application state management
- S22.04 — Information hydration and synchronization
- S22.05 — Session runtime management
- S22.06 — Network execution management
- S22.07 — Local caching and temporary persistence
- S22.08 — Background and application lifecycle
- S22.09 — Runtime recovery and platform compatibility

### 05. Individual functionality

#### S22.01 — Application initialization

- **Input:** Launch, device, session and approved configuration.
- **Processing:** Initialize essentials, establish customer state and load required information.
- **Output:** Usable approved entry state.
- **Rule:** Optional failures must not block independent functionality.
- **Example:** Home opens despite optional progress failure.

#### S22.02 — Navigation runtime

- **Input:** Approved action, route, destination and handoff context.
- **Processing:** Execute approved navigation and preserve parameters/back behavior.
- **Output:** Correct destination and state.
- **Rule:** No lost context or unauthorized paths.
- **Example:** Discover hairstyle to Stylist.

#### S22.03 — Application state management

- **Input:** Interactions, domain responses, workflow and runtime events.
- **Processing:** Maintain coherent state, distinguish pending/confirmed and reject stale overwrite.
- **Output:** Consistent application representation.
- **Rule:** Local state is not competing authority.
- **Example:** Confirm save only after success.

#### S22.04 — Information hydration and synchronization

- **Input:** Launch, feature entry, changes, cache and authoritative responses.
- **Processing:** Load/refresh relevant information and resolve freshness.
- **Output:** Current or qualified information.
- **Rule:** No cross-account hydration.
- **Example:** Refresh Today and My Looks after garment unavailable.

#### S22.05 — Session runtime management

- **Input:** Account state, credentials, expiry and account changes.
- **Processing:** Maintain session, coordinate renewal and isolate prior account.
- **Output:** Valid guest or authenticated context.
- **Rule:** Invalid authorization cannot permit protected operations.
- **Example:** Discard previous-account pending response.

#### S22.06 — Network execution management

- **Input:** Communication request, connectivity and recovery policy.
- **Processing:** Distinguish transport/business failure and recover safely.
- **Output:** Accurate result or limitation.
- **Rule:** Lost response does not prove uncommitted operation.
- **Example:** Resolve save status before retry.

#### S22.07 — Local caching and temporary persistence

- **Input:** Eligible data, freshness, account scope and storage policy.
- **Processing:** Reuse local representations with expiry, invalidation and removal.
- **Output:** Qualified efficient local information.
- **Rule:** Cache cannot bypass authorization or current decision requirements.
- **Example:** Catalogue reuse without stale wardrobe assumption.

#### S22.08 — Background and application lifecycle

- **Input:** Foreground, suspension, termination and platform events.
- **Processing:** Preserve eligible state and manage operations within platform limits.
- **Output:** Coherent lifecycle behavior.
- **Rule:** No unsupported background execution promise.
- **Example:** Restore unfinished builder after suspension.

#### S22.09 — Runtime recovery and platform compatibility

- **Input:** Errors, interruption, permissions and device constraints.
- **Processing:** Recover eligible functionality and isolate affected components.
- **Output:** Recovered state or limitation.
- **Rule:** Platform differences cannot alter business semantics.
- **Example:** Camera denial does not disable Discover.

### 06. Required inputs

Device/platform, configuration, account/session, navigation, workflow, domain data, network, cache metadata, permissions and lifecycle events.

### 07. Processing and technical rules

Launch → essential initialization → guest/authenticated context → essential hydration → approved entry → remaining eligible loads. Runtime states: initializing, hydrating, ready, refreshing, processing, partially available, disconnected, recovering, authorization required, suspended. Information states: not requested, loading, available, empty, stale, failed, unauthorized. Local tab/search/pending/temporary selection/cache differs from authoritative preferences, wardrobe, looks, completion and progress.

### 08. Outputs

Initialized state, navigation, session, synchronized information, cache, operation status, recovery and platform handling. Example U001/WF001 builder processing, network interrupted, wardrobe retrieved, generation pending; resolve status and context.

### 09. Ownership and lifecycle

Temporary execution state only; durable business information owned by S01–S19 via S20. Local storage requires purpose, scope, freshness and removal; no unnecessary sensitive retention.

### 10. Internal coordination

01+05 initialization/session; 02–03 navigation/state; 04+07 hydration/cache; 06 network; 08–09 lifecycle/recovery.

### 11. External dependencies

S01, S13–S15, S20–S21, S23–S24 and supported Android/iOS capabilities.

### 12. Shared intelligence

Activate intelligence through approved workflows; no local duplication of M2–M5; navigation and basic retrieval do not inherently require AI.

### 13. New and returning customers

First launch approved; guest permitted; sign-in hydrate; returning restore; unfinished task eligible restoration; tab continuity; restart durable retrieval; disconnected accurate status; account change isolate; revoked permission limit affected capability.

### 14. Failure and recovery

Initialization failure preserve independent; navigation unavailable approved recovery; stale response reject; expiry resolve; network status accurate; cache invalid refresh/remove; suspension preserve; camera denied limit; storage failure no false persistence; termination restore; account switch discard old result.

### 15. Acceptance criteria

Demonstrate initialization, navigation, coherent state, session, hydration, cache, network recovery and equivalent Android/iOS behavior. Verify actual native camera, permissions, lifecycle, keyboard, media selection, secure storage, storage pressure and network transitions; browser build insufficient.

### 16. Extensibility and limitations

Extend approved features without duplicate state; no new offline workflows, notifications, scheduling, desktop or platforms authorized.

## 5. Authoritative ownership

| System | Authority | Technical contribution |
|---|---|---|
| S01 | Identity/account | Authorized persistence and session |
| S02 | Profile/preferences | Durable current information |
| S03 | Appearance | Attributes and media |
| S04 | Intention | Objective continuity |
| S05 | Wardrobe | Owned resources |
| S06 | Fashion knowledge | Versioned knowledge |
| S07 | Visual catalogue | Eligible assets |
| S08 | Discovery | Exploration context |
| S09 | M2 derived understanding | Authorized retrieval |
| S10 | M3 fashion intelligence | Eligible knowledge access |
| S11 | M4 decisions | Inputs and results |
| S12 | M5 quality | Validation trace |
| S13 | Workflow | Execution state |
| S14 | Stylist conversation | Continuity |
| S15 | Home coordination | Hydration/refresh |
| S16 | Looks | Durable relationships |
| S17 | Actions | Action state |
| S18 | Progress | Authoritative measures |
| S19 | Outcomes | Evidence and learning |

## 6. Fourteen combined functional sublayers

- TF01: Authorized access — S01/S20–23: scope.
- TF02: Durable customer information — S01–04/S20.
- TF03: Domain persistence — S05–08/S16–19/S20.
- TF04: Knowledge infrastructure — S06/M3/S20–21.
- TF05: Media infrastructure — S03/S05/S07/S20–23.
- TF06: Internal communication — S21 and functional systems.
- TF07: AI integration — S21/M2–5.
- TF08: External information — S07/S08/S21.
- TF09: Initialization — S22/S01/S15/S21.
- TF10: State/navigation continuity — S13/S14/S22.
- TF11: Synchronization/cache — S20–22 and owners.
- TF12: Consistency/versioning — S20/S21 and owners.
- TF13: Failure recovery — S13/S20–24.
- TF14: Lifecycle/deletion — S20–24 and owners.

Illustrative execution: S22 ↔ S21 ↔ responsible business systems/intelligence ↔ S20. Shorter valid paths permitted.

## 7. Combined execution scenarios

### A. Add wardrobe item
S22 capture/selection and permission → S21 authorized request → S05 ownership and representation → optional S21 vision and S05 validation → S20 persist item/media → S21 actual status → S22 refresh → S05 communicates availability. Optional analysis failure may permit approved manual path; persistence failure cannot establish confirmed ownership.

### B. Owned-only outfit
Returning customer with six items, office presentation: S22 activates builder; S13/S14/S04 objective; M2 retrieves context; S05 retrieves available resources; M3 retrieves eligible knowledge; M4 generates feasible candidates; M5 validates; S21 returns result; S22 presents; S16 saves/selects on request through S20/S21; S22/S15 refresh. No technical system decides suitability.

### C. Garment removed
S05 marks unavailable; S20 confirms update; S21 communicates change; M2/M4 refresh resources, S16 revalidates looks, S17 unfinished actions, S15 Today; S22 synchronizes. Historical wear remains valid unless independently corrected.

### D. Interrupted save
| Condition | Recovery |
|---|---|
| Request never reached system | Safe authorized retry with operation identity/current context |
| Save committed, response lost | Resolve existing association, no duplicate |
| Unknown completion | Resolve status or safely repeatable operation before success claim |
| Explicit persistence failure | Accurate failure and approved recovery |
S22/S21/S16/S20 coordinate.

### E. Account switch during AI analysis
Original request remains bound to original account and operation. Never display result in new session. Completion, persistence or cancellation follows original authorization and lifecycle. S01/S13/S20–23 coordinate.

## 8. Caching and synchronization

| Category | Control |
|---|---|
| Shared content | Rights and freshness |
| Knowledge | Version and publication eligibility |
| Profile | Account scope and correction invalidation |
| Wardrobe | Current availability validation |
| Decision | Context and dependency versions |
| Progress | S18 freshness |
| Media | Privacy, access and storage limits |
| Temporary workflow | Session and lifecycle validity |

Reuse only if authorized, eligible for purpose, fresh and consistent with operation requirements. If unauthorized block; if ineligible do not reuse; if stale refresh/revalidate. Wardrobe requires current availability; knowledge current eligible version; visual rights; decisions dependency checks; progress authoritative S18 measure.

Change propagation: S02→M2/personalized consumers; S03→suitability; S04→workflow/Today; S05→owned-only decisions/actions; S06→knowledge/active decisions; S07→catalogue/saved references; S17→actions/progress; S18→Home/Me; S19→derived understanding/quality; S01→account-scoped runtime/cache. Refresh affected information, not necessarily entire app.

Offline: eligible local content conditionally available; missing remote information limited; remote intelligence not assumed; server save requires confirmation; protected modifications only approved synchronization policy; eligible unfinished local state may restore; expired protected access governed by authorization. No offline-first or queued mutations authorized.

## 9. Knowledge and media

Knowledge: S06 structured concepts/evidence/lifecycle → S20 validation/persistence → S20/S21 retrieval → S06/M3/M5 eligibility/applicability → M4 utilization → M5 trace. Existence, indexing, retrieval, eligibility, applicability and actual contribution are separate. Preserve DEC-032/033, DEC-054 and K5-D11 restrictions; supported claims, review, usage assessment and separate release authorization where required. No new publication authority.

Media: S03 appearance photo protected; S05 wardrobe image protected relationship; S07 external hairstyle/outfit rights-aware; S16 look source relationships; S19 authorized evidence. Acquisition, validation, storage, retrieval, temporary access, processing, replacement and deletion preserve source and permitted use. Photo removal assesses thumbnails, caches, temporary copies and derived information under policy. Withdrawn visual rights prevent unauthorized reuse; permitted historical metadata follows its own lifecycle.

## 10. Thirty logical communication contracts

- TF-C01: S01 → S20: authorized account persistence.
- TF-C02: S02–04 → S20: customer information operations.
- TF-C03: S05 → S20: wardrobe persistence/retrieval.
- TF-C04: S06 → S20: versioned knowledge.
- TF-C05: S07 → S20: visual metadata/assets.
- TF-C06: S16–19 → S20: look/action/progress/evidence.
- TF-C07: S20 → owners: confirmed persistence/failure.
- TF-C08: S20 → authorized consumers: version-aware retrieval.
- TF-C09: Owners → S20: correction/lifecycle.
- TF-C10: S23 → S20: access/retention.
- TF-C11: S22 → S21: authorized application request.
- TF-C12: S21 → S22: structured result.
- TF-C13: S13 → S21: execution communication.
- TF-C14: M2 → domain interfaces: relevant context.
- TF-C15: M3 → S06/S20: eligible knowledge.
- TF-C16: M4 → S21: decision capability.
- TF-C17: M5 → S21/S20: validation information.
- TF-C18: S21 → AI provider: minimized approved request.
- TF-C19: AI provider → S21: observation/result.
- TF-C20: S21 → S07: candidate visuals.
- TF-C21: S21 → S08: contextual/trend signals.
- TF-C22: S21 → S13: dependency/recovery status.
- TF-C23: S01 → S22: account/session lifecycle.
- TF-C24: S13 → S22: workflow state.
- TF-C25: S14 → S22: conversation continuity.
- TF-C26: S15 → S22: Home coordination.
- TF-C27: Owners → S22: refresh/invalidation.
- TF-C28: S23 → S21/S22: security requirements.
- TF-C29: S20–22 → S24: operational evidence.
- TF-C30: S24 → S20–22: configuration/recovery controls.

All contracts preserve authorization, ownership, relevant context, actual status and applicable versions. D06 defines physical interfaces, payloads, transaction boundaries and event mechanisms.

## 11. Customer technical lifecycle

| Stage | S20 | S21 | S22 |
|---|---|---|---|
| First launch | Eligible shared information | Available communication | Initialize |
| Guest | No fabricated account | Permitted operations | Guest state |
| Registration | Identity persistence | Account operation | Session |
| Profile development | Customer information | Updates | Hydrate |
| First wardrobe item | Resource/media | Operation | Actual result |
| First recommendation | Applicable trace | Intelligence access | Present |
| First save | Confirmed association | Status | Synchronize |
| Returning | Current information | Eligible reuse | Restore |
| Multiple devices | Authoritative state | Versions | Refresh |
| Correction | Updated truth | Relevant changes | Invalidate |
| Account removal | Lifecycle | Dependencies | Remove inaccessible context |

## 12. Failure isolation and recovery

S20 handles database outage, invalid relationships, concurrent changes, media failures, stale knowledge and corruption (with S24). S21 handles timeout, invalid provider output, API mismatch and dependency recovery. S22 handles network (with S21), stale state, session expiry (with S01) and termination. All three prevent duplicate effects; S23 blocks account mismatch; S24 coordinates repeated infrastructure failures. Preserve actual status, identity, current requirements, integrity and quality; bound retries and stop indefinite processing.

Language AI outage: independent wardrobe, saved looks and catalogue may remain; affected new AI assistance limited. Visual provider outage: eligible existing catalogue may remain. Progress failure: independent Home/Discover/Wardrobe remain; no fabricated progress. Camera denial: independent features and approved alternative input remain. Persistence outage: safe eligible read-only content may remain; no confirmed durable mutation. Availability depends on each feature's authorization and dependencies.

## 13. Efficiency

Twelve dimensions: relevant retrieval, avoid duplicate persistence, appropriate query mechanisms, avoid redundant communication, conditional AI, minimized authorized context, eligible cache reuse, targeted synchronization, appropriate media representations, nonblocking initialization, safe recovery without repeated commits, device memory/storage/processing management.

Illustrative retrieval: 300 records × 4 KB = 1,200 KB; 30 relevant × 4 KB = 120 KB; 1,080 KB avoided (90%). General reduction = 1 − relevant/total. Excludes protocol overhead/media; filtering must preserve valid candidates.

Illustrative AI activation: 10,000 daily operations × 2 calls = 20,000 calls if indiscriminate; 30% requiring AI × 2 = 6,000; 14,000 avoided (70%). Not actual traffic, cost or approved budget. Basic save, retrieval and navigation need not invoke AI. D08 establishes measured latency, throughput, memory, storage and cost budgets.

## 14. Quality and acceptance

S20: durability, integrity, retrieval correctness, consistency, version and lifecycle. S21: communication, compatibility, provider reliability, validation, isolation. S22: initialization, navigation, state, synchronization, responsiveness, recovery. Combined: E2E correctness, authorization, efficiency and continuity. Evaluate component, system, combined execution, actual feature and customer lifecycle levels.

- TF-T01: New launch → approved usable state.
- TF-T02: Returning authenticated customer → authorized hydration.
- TF-T03: Create wardrobe item → durable correct record.
- TF-T04: Restart → confirmed information available.
- TF-T05: Persistence failure → no false confirmation.
- TF-T06: Duplicate save → no duplicate effect.
- TF-T07: Concurrent wardrobe change → conflict detected.
- TF-T08: Cross-account relationship → rejected.
- TF-T09: Preference correction → current value.
- TF-T10: Draft indexed → no unauthorized customer use.
- TF-T11: Knowledge version change → refresh.
- TF-T12: Photo removed → applicable lifecycle.
- TF-T13: Visual rights withdrawn → prevent unauthorized reuse.
- TF-T14: Invalid AI structure → reject or resolve.
- TF-T15: Uncertain AI observation → preserve uncertainty.
- TF-T16: Provider outage → independent features functional.
- TF-T17: Rate limit → bounded handling.
- TF-T18: API incompatibility → no silent misinterpretation.
- TF-T19: Network interrupted before save → accurate recovery.
- TF-T20: Save committed response lost → no duplicate.
- TF-T21: Wardrobe retrieval failure → not empty.
- TF-T22: Cached resource unavailable → revalidate.
- TF-T23: Account switch during request → isolate.
- TF-T24: Session expiry → restrict protected access.
- TF-T25: Discover-to-Stylist → approved context/navigation.
- TF-T26: Suspension → preserve eligible state.
- TF-T27: Termination → safe eligible restoration.
- TF-T28: Camera denial → independent functionality.
- TF-T29: Progress retrieval failure → no fabricated progress.
- TF-T30: Home/Me progress → consistent authority.
- TF-T31: Native Android lifecycle → correct behavior.
- TF-T32: Native iOS lifecycle → correct behavior.
- TF-T33: Partial deletion failure → track unresolved scope.
- TF-T34: Repeated dependency failure → controlled termination/recovery.
- TF-T35: Eligible cache → safe reuse.
- TF-T36: Older response after newer update → preserve newer state.

Expected scenarios only; no tests executed.

## 15. Architectural safeguards

- TF-R01: Retain authoritative business owner.
- TF-R02: Preserve authorized customer scope.
- TF-R03: Confirmed operations reflect actual durable effects where required.
- TF-R04: Distinguish missing, empty, failed and unauthorized.
- TF-R05: Technical validation does not substitute for business validation.
- TF-R06: Preserve relationship integrity.
- TF-R07: Handle concurrent modifications safely.
- TF-R08: Prevent unintended duplicate effects.
- TF-R09: No silent historical rewrite.
- TF-R10: Preserve knowledge lifecycle and eligibility metadata.
- TF-R11: Indexing does not establish publication or rankability.
- TF-R12: Preserve media privacy and rights.
- TF-R13: Follow authorized retention/deletion.
- TF-R14: Internal communication preserves domain authority.
- TF-R15: APIs communicate accurate operation semantics.
- TF-R16: Contracts compatible and traceable.
- TF-R17: External access authorized.
- TF-R18: Minimize provider customer information.
- TF-R19: Validate provider output.
- TF-R20: Substitution preserves capability and privacy.
- TF-R21: Bound dependency recovery.
- TF-R22: Isolate independent failures.
- TF-R23: Avoid unnecessary startup blocking.
- TF-R24: Preserve approved navigation/context.
- TF-R25: Local state not competing authority.
- TF-R26: Hydration preserves scope/freshness.
- TF-R27: Isolate previous account.
- TF-R28: Network failure does not establish success or failure.
- TF-R29: Cache preserves authorization/eligibility.
- TF-R30: Invalidate affected representations on source change.
- TF-R31: Safe eligible interruption recovery.
- TF-R32: Equivalent Android/iOS business semantics.
- TF-R33: Avoid unnecessary sensitive trace retention.
- TF-R34: Efficiency preserves correctness/quality/authorization.
- TF-R35: Justify physical complexity.
- TF-R36: Preserve approved UI/UX.

## 16. Approval and deferred decisions

Previously established: S20–S22 responsibilities, D02-R1 ownership, D04-R1 intelligence, R1.1–R1.5 customer systems, Android/iOS and frozen UI/UX. Functional elaborations approved by this handoff: 26 subsystem definitions, 48 dimensions, lifecycle, result/runtime states, caching, 14 combined layers, 30 contracts, 36 safeguards and 36 acceptance scenarios. Numerical examples illustrative only. Physical schemas, endpoints and payloads deferred to D06; topology and provider selection not authorized; thresholds deferred to D08. No repository or implementation verification performed. This Markdown consolidates the review specification in text, not a verbatim rendering of its interactive presentation.

## 17. Progress and placement

22/24 systems defined (91.7%); 6/8 packages approved; 183 elaborated responsibilities across R1.1–R1.6. Definition coverage, not implementation readiness. Repository destination: `docs/expected_product/systems/06_TECHNICAL_FOUNDATION.md`. Next R1.7 S23 Security & Privacy and S24 Operations & Production Reliability; then R1.8 combined architecture; then D05 feature mapping, D06 data/communication, D07 journeys, D08 production requirements.
