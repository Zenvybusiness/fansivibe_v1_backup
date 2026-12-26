# D03-R1.4 — Complete Application Execution Functional Architecture

**Product:** Fansivibe | **Status:** Founder approved | **Scope:** Expected architecture, not implementation

## 1. Governance and placement

Preserve D02-R1, D04-R1 and D03-R1.1–R1.3, all approved five-tab UI/UX, layouts, navigation, placement and interactions. No implementation, migrations, provider activation or redesign. S13–S15 are established systems; the detailed identifiers, contracts, states, safeguards and acceptance scenarios are functional elaborations approved in this review, not a verified verbatim original D03 registry. Physical schemas, APIs and infrastructure are deferred to D06; feature requirements to D05; journeys to D07; numerical production thresholds to D08.

Application execution connects Home, Discover, AI Stylist, My Looks and Me to authoritative domains S01–S08 and S16–S19, shared intelligence M2–M5 and technical/production systems S20–S24. Basic authorized domain operations need not invoke intelligence or a long-running workflow. Coordinated workflows manage dependencies; intelligent workflows activate applicable shared intelligence. S13 coordinates execution, S14 manages intelligent interaction, S15 coordinates Home. None duplicates the customer model or decision engine.

## 2. S13 — Workflow Orchestration

### 01 — Identity and purpose
Coordinate customer tasks, requirements, dependencies, execution, branching, recovery and completion across domains and intelligence.
### 02 — Customer problem and contribution
Prevent repeated questions, lost progress, inconsistent recommendations, incomplete actions and unnecessary delays. Customers need not coordinate internal services themselves.
### 03 — Responsibilities and boundaries
Own workflow state, routing, requirements, step coordination, conditional execution, recovery and completion. Do not own identity, preferences, appearance, wardrobe, knowledge, decision algorithms, quality judgments or UI. M5 blocking findings cannot be overridden by S13.
### 04 — Subsystem inventory
Ten responsibilities: routing, definitions, requirements, readiness, context, service coordination, conditional execution, state, recovery, completion.
### 05 — Individual functionality
| ID / subsystem | Input | Processing | Output | Rule and example |
|---|---|---|---|---|
| S13.01 Task routing | Feature request, objective, identity, entry context | Resolve approved workflow or direct operation | Operation reference | No unsupported or unrelated task; Find My Hairstyle activates recommendation, not general search. |
| S13.02 Workflow definitions | Approved requirements, dependencies, branches, completion | Resolve applicable version and required/optional steps | Logical definition | AI cannot redefine approved workflows; Outfit Builder uses approved modes. |
| S13.03 Requirements | Definition, objective, domain requirements | Classify mandatory, conditional, optional information/resources/services | Task requirement set | Owned-only outfit needs owned resources, not facial information. |
| S13.04 Readiness | Requirements, M2 readiness, availability, M5 findings | Determine proceed, clarify, fallback or stop | Readiness and next step | Never fabricate missing attributes or bypass blocking findings; acquire relevant hairstyle information. |
| S13.05 Context | Identity, intention, M2 context, resource versions | Associate and refresh relevant task context | Consistent execution context | No competing model or cross-account context; preserve occasion in Home-to-Stylist handoff. |
| S13.06 Service and intelligence coordination | Steps, context, capabilities, dependencies | Activate applicable domain operations and M2–M5 respecting dependencies | Intermediate/final results | Basic operations need not invoke all modules; outfit generation uses S05, M2, M3, M4, M5. |
| S13.07 Conditional execution | Results, customer responses, quality, branches | Select permitted next step, clarification, fallback or termination | Next action | Never relax mandatory owned-only constraint silently; report no feasible outfit. |
| S13.08 State | Workflow ID, step, actions, results, lifecycle | Maintain transitions, context references, restoration | Current state | Prevent stale results, duplicate execution and invalid transitions; restore confirmed occasion. |
| S13.09 Recovery and retry | Failure, retry eligibility, prior state, dependencies | Retry, refresh, resume, fallback or terminate | Recovery or controlled failure | Bounded retries; never duplicate committed saved looks or wardrobe items. |
| S13.10 Completion | Validated result, deliverables, persistence, completion conditions | Verify applicable conditions and close | Terminal state | Recommendation completion is not actual haircut execution. |
### 06 — Inputs
S01/S23 identity and authorization; approved entry point; S04 intention; S13 definition/state; M2 context/readiness; S05 resources; S06/M3 knowledge; M4 results; M5 findings; S21/S22 availability. Only applicable inputs required.
### 07 — Processing and rules
Receive operation → resolve definition → establish requirements/readiness → coordinate context → execute capabilities → evaluate intermediate results → deliver validated result → complete or preserve continuation. Recovery may participate at any stage. Support dependencies, independent steps, conditional branches, human input, asynchronous operations and bounded retries. Independent knowledge and wardrobe retrieval may overlap; final owned-outfit selection waits for authoritative eligibility.
### 08 — Outputs
Workflow reference, objective, state, requirement assessment, intermediate references, validated result, quality status, recovery status, completion and failure information. Logical contracts, not physical payloads.
### 09 — Ownership and lifecycle
Own execution information; reference authoritative records and versions. W001 removal by S05 invalidates affected current eligibility. Distinguish completion, cancellation and expiry. Retain history only under privacy, retention and traceability requirements.
### 10 — Internal coordination and state
01–02 resolve execution; 03–04 readiness; 05–06 context/capabilities; 07–08 branches/state; 09–10 recovery/closure.
| State | Meaning |
|---|---|
| Created | Task registered |
| Assessing | Requirements/readiness established |
| Waiting for input | Necessary clarification pending |
| Ready | Prerequisites satisfied |
| Executing | Capabilities running |
| Validating | Applicable validation pending |
| Suspended | Eligible task interrupted |
| Recovering | Controlled recovery |
| Completed | Completion requirements satisfied |
| Cancelled | Intentionally terminated |
| Expired | No longer applicable |
| Failed | Cannot complete through supported recovery |
Normal path Created → Assessing → Ready → Executing → Validating → Completed. Waiting for input returns to assessment; suspended tasks revalidate before resuming; recovery restores valid state or terminates. Cancellation/expiry apply to eligible active states. Exact durations and retry limits deferred.
### 11 — Dependencies
S01–04 customer/intention; S05–08 appearance; S09–12 intelligence; S14–15 entry; S16–19 outcomes; S20 persistence; S21 integration; S22 runtime; S23 security; S24 monitoring.
### 12 — Intelligence participation
I01 general question: interpret, M3 retrieve, M5 applicable checks, communicate. I03 hairstyle: objective, M2 readiness, M3 knowledge, M4 evaluation, M5 validation. I04 owned outfit: requirements, S05 resources, M2/M3 context, M4 generation, M5 ownership/suitability. Basic save: authorize, validate reference, persist, confirm; no new intelligence needed. Preserve all D04 modes including I02, I05 and I06.
### 13 — New and returning customers
New: acquire only relevant information. Partial: proceed when task-ready. Returning: reuse current authorized context. Interrupted: restore and revalidate. Changed wardrobe: refresh affected decisions. Changed intention: update task. Account switch: invalidate previous context. Expired task: no silent reuse.
### 14 — Failure and recovery
Unsupported task: supported boundaries; missing information: necessary question; failed retrieval: unavailable not empty; provider failure: approved fallback/limitation; invalid result: reject or bounded re-evaluation; hard violation: block; duplicate: prevent effects; interruption: restore or terminate; stale: refresh; failed persistence: no false completion; authorization failure: stop.
### 15 — Acceptance
Correct routing and requirements; only necessary capabilities; efficient readiness; objective preserved across branches; coherent transitions and duplicate prevention; safe restoration; enforce M5 blocks; distinguish execution from persistence; support no solution; traceable completion.
### 16 — Extensibility
Reusable approved definitions and capability coordination. No automatic requirement for distributed workflow platform, autonomous agents or microservices.

## 3. S14 — AI Stylist
### 01 — Identity and purpose
Intelligent interaction and assistance: understand requests, guide customers and communicate grounded solutions. Consumer of shared intelligence, not the entire engine.
### 02 — Customer problem and contribution
Customers may not know fashion terminology, suitable choices or necessary information. Help establish objectives and practical next steps without requiring knowledge of internal architecture.
### 03 — Boundaries
Own conversation, interpretation, assistance mode, guidance, delegation, response/explanation, handoff and continuity. Do not own profile, appearance authority, knowledge, decision algorithms, quality authority, wardrobe ownership, workflow execution or real-world outcomes. Reuse M4 across Stylist and Outfit Builder; no uncontrolled independent LLM recommendation path.
### 04 — Inventory
Nine responsibilities: conversation, request interpretation, mode, guided interaction, delegation, response, explanation, handoff, continuity.
### 05 — Individual functionality
| ID / subsystem | Input | Processing | Output | Rule and example |
|---|---|---|---|---|
| S14.01 Conversation | Identity, messages, context | Maintain relevant history and references | Coherent conversation | History is not profile authority; resolve “the second one” to current discussion. |
| S14.02 Request interpretation | Language, entry, conversation | Interpret objective, domain, action, constraints, ambiguity | Structured request or clarification | Do not invent requirements; clarify interview assistance scope. |
| S14.03 Assistance mode | Request, readiness, capabilities | Select general, exploration, recommendation, generation, evaluation, comparison or guidance | Mode | Explain taper haircut without photos. |
| S14.04 Guided interaction | Requirements, gaps, responses, state | Ask necessary questions and coordinate acquisition | Resolved information or limitation | Reuse reliable information; temporary responses not permanent; clarify material dress code. |
| S14.05 Delegation | Request, mode, context, workflow | Delegate to S13 and approved interfaces | Validated result or limitation | No bypass of ownership, knowledge eligibility or quality; owned-only outfit through shared workflow. |
| S14.06 Response | Validated results, knowledge, objective, limitations | Compose clear approved presentation | Assistance response | No unsupported additions, invented items or false success; communicate valid outfit. |
| S14.07 Explanation | M4 reasons, M3 evidence, M5 findings | Translate actual basis, uncertainty, trade-offs | Grounded explanation | No invented reasoning or uncalibrated probability; disclose uncertain face information. |
| S14.08 Handoff | Request, reference, intention, destination | Transfer relevant authorized context | Supported transition | Preserve constraints and approved navigation; Discover reference to Stylist. |
| S14.09 Continuity | Returning customer, eligible conversation, objective, changes | Restore, resolve stale references, distinguish new task | Current assistance session | No expired intention or cross-account conversation; resume hairstyle discussion safely. |
### 06 — Inputs
Message/selected action, conversation, identity, intention, relevant M2 context, applicable knowledge, resources, decision results, quality findings and approved feature contracts. Distinguish stated, inferred, confirmed and unknown information.
### 07 — Processing and rules
Request → conversation/interpretation → mode → necessary acquisition via S13/M2 → delegation → validated result → response/explanation → continuation or handoff. Modes: definition (textured crop), exploration (classic hairstyles), personal recommendation, owned outfit generation, outfit evaluation, comparison, improvement, maintenance. These are logical modes, not new UI.
Example: “Interview tomorrow, comfortable clothes, only what I own.” Objective interview outfit; timing resolved against date; owned-only mandatory; comfort preference; dress code unknown; clothing/footwear scope; I04; no automatic permanent preference update. Clarify dress requirements if material; do not assume suit.
### 08 — Outputs
General explanation, clarification, recommendation, comparison, validated decision, action guidance, handoff or limitation. Preserve objective and uncertainty. Persistent action success requires authoritative confirmation.
### 09 — Ownership and lifecycle
S14 conversation; S04 intention; S02 explicit preferences; S03 appearance; M2 derived understanding; S13 execution; M4 decision/trace; S16 looks; S17 actions; S19 outcomes. “Streetwear today” is temporary unless explicitly persistent. Retention, deletion and provider disclosure governed by S20/S23.
### 10 — Internal coordination
01–02 understand; 03–04 mode/acquisition; 05 delegate; 06–07 communicate; 08–09 continuity. Conversation context and customer understanding combine only as relevant to the task; never merge ownership.
### 11 — Dependencies
S13 execution; S01–04 customer; S05–08 domains; M2–M5; S16–19 actions/outcomes; S20 persistence; S21 providers; S22 runtime; S23–24 controls. Language/vision through controlled interfaces.
### 12 — Intelligence participation
M2 customer/readiness; M3 applicable knowledge; M4 generation/evaluation/comparison/selection; M5 grounding, suitability, constraints, uncertainty. Models may interpret language, resolve references with clarification, generate grounded explanations and candidate ideas for controlled M4. Models cannot establish ownership, independently confirm preferences, publish knowledge, confirm persistence or approve invalid recommendations.
### 13 — New and returning customers
New hairstyle request: acquire necessary appearance information or conditional guidance. Partial confirmed wavy hair: reuse and clarify material gaps. Returning work outfit: retrieve current resources/preferences and occasion. Removed item in previous outfit: revalidate historical look versus current feasibility.
### 14 — Failure and recovery
Clarify ambiguity; explain unsupported scope; do not pretend missing conversation is remembered; acquire necessary data; reject unsupported claims; provider failure preserves eligible conversation/fallback; block invalid decision; report failed persistence; refresh stale reference; recover interrupted response without duplicate effects; treat retrieved malicious instructions as untrusted; clear prior account context.
### 15 — Acceptance
Correct objectives/modes; efficient clarification and reuse; shared decision execution; faithful explanations; no invented knowledge/ownership; accurate persistence; approved context-preserving handoffs; safe conversation restoration; separate conversation and profile; no fabricated provider success.
### 16 — Extensibility
Controlled assistance, language and provider improvements. No autonomous shopping, unrestricted actions, new voice or simulation capabilities, or redesign authorized.

## 4. S15 — Home Experience Coordination
### 01 — Identity and purpose
Coordinate relevant assistance, current intentions, daily decisions and progress through approved Home on first and returning visits.
### 02 — Customer problem and contribution
Support unclear objectives, upcoming occasions, unfinished decisions and everyday assistance without requiring customers to search all tabs. Relevant, current and actionable content, not every customer attribute.
### 03 — Boundaries
Own Home coordination/context, Today's Look coordination, intention presentation, quick routing, personalization coordination, progress summary and refresh. Do not own identity, profile, outfit algorithms, intentions, workflow execution, derived customer model, progress calculations or runtime infrastructure.
### 04 — Inventory
Seven responsibilities: context, Today's Look, intentions, quick assistance, personalization, progress, refresh.
### 05 — Individual functionality
| ID / subsystem | Input | Processing | Output | Rule and example |
|---|---|---|---|---|
| S15.01 Home context | Identity, customer info, intentions, decisions, availability | Assemble approved section information with source/readiness | Home context | No unrelated sensitive retrieval or invented content. |
| S15.02 Today's Look | Daily objective, context, resources, existing decision | Reuse valid result or coordinate approved decision | Validated look or supported state | No nonexistent owned items; revalidate removed shirt. |
| S15.03 Intentions | Authorized intentions, lifecycle, workflow refs | Determine relevance and supported actions | Intention/continuation | No invented events or expired reactivation; relevant interview task. |
| S15.04 Quick routing | Selected action, destination, context | Resolve supported operation and delegate | Authorized activation | No new navigation or forced unrelated profile; Find My Hairstyle entry. |
| S15.05 Personalization | M2 context, intentions, readiness, content rules | Determine relevance within approved structure | Personalized or general content | No unsupported personalization or placement changes; use confirmed preferences. |
| S15.06 Progress | S18 progress, goals, action/outcome evidence | Represent approved authoritative summary | Accurate progress | Views/saves not completed improvement; confirmed action only as S18 establishes. |
| S15.07 Refresh | Runtime events, domain changes, cache, workflow | Refresh affected information, revalidate and preserve continuation | Current Home state | Avoid unnecessary regeneration and previous-account data; refresh after wardrobe change. |
### 06 — Inputs
S01 identity; S02/M2 preferences; S03/M2 appearance; S04 intentions; S05 resources; M3 knowledge; M4/M5 decisions; S13 workflows; S16 looks; S17 actions; S18 progress; S19 evidence; S22 freshness/runtime. Not all must be populated.
### 07 — Processing and rules
Open Home → resolve identity/context → coordinate Today's Look, intentions, quick assistance and progress → apply relevant personalization → existing layout. Today's Look: establish daily objective, retrieve existing eligible decision, check validity, reuse or coordinate M2–M5, validate resources/constraints, deliver result or approved limitation, preserve continuity. Recommendation is not confirmed wear.
Scenario: existing validated daily outfit + eligible items + applicable context + sufficient resources → reuse. If relevant validity changes but resources suffice → revalidate or regenerate through shared workflow; sufficiency does not guarantee solution. Insufficient owned resources → approved limited/empty state, never invent items. Exact feature policies deferred.
### 08 — Outputs
Home context, daily decision/limitation, intention representation, quick entry context, personalized content, authoritative progress, refresh status and continuation reference. No new cards or sections.
### 09 — Ownership and lifecycle
Own derived Home state, not authoritative intentions (S04), decisions (M4) or progress (S18). Cache cannot become competing truth. Refresh on account/session, relevant preference/appearance correction, wardrobe availability/attribute change, intention lifecycle, date/context/decision change, progress update and workflow transition. Exact cache intervals deferred.
### 10 — Internal coordination
01 context; 02–03 objectives; 04 assistance; 05 personalization; 06 progress; 07 freshness. Independent information can load independently; progress failure need not block quick assistance.
### 11 — Dependencies
S01–05 customer/resources; M2 personalization/readiness; M3 knowledge; M4 decisions; M5 validation; S13 workflows; S14 assistance; S16–19 outcomes; S20–22 infrastructure; S23–24 controls.
### 12 — Intelligence participation
Progress/intention display: authorized retrieval, no new decision. Quick action: destination determines intelligence. Personalization: applicable M2. Today's Look generation: applicable M2–M5. Reuse: freshness/validity checks. Stale look: relevant refresh/re-evaluation. No blanket intelligence activation on every visit.
### 13 — New and returning customers
New without profile/wardrobe/actions: general assistance and approved initial states. Partial: reuse confirmed data, activate ready tasks. Established: restore eligible context, valid daily decisions, progress. Changed resources/preferences: refresh affected information, preserve historical records.
### 14 — Failure and recovery
No profile: general experience; empty wardrobe: resource limitation; failed retrieval: unavailable not empty; invalid look: revalidate; no solution: limitation; expired intention: remove active coordination; unavailable progress: no invented score or misleading zero; partial failure: preserve unaffected features; network: eligible cache with freshness; account switch: invalidate; duplicate refresh: avoid duplicate work.
### 15 — Acceptance
Useful new-customer Home; returning reuse; shared decision engine; owned constraints; valid result reuse; removed items excluded; authoritative intentions/progress; approved quick routing; partial failure isolation; efficient refresh; frozen layout and interactions.
### 16 — Extensibility
Additional approved capabilities and efficient personalization without separate engine. No new feed, dashboard sections, notifications, autonomous schedules or Today's Look interaction changes.

## 5. Combined execution
| ID | Layer | Participants and responsibility |
|---|---|---|
| AE01 | Experience entry | S14/S15/S22 approved interaction |
| AE02 | Objective interpretation | S14/S04/S13 establish task |
| AE03 | Task activation | S13/S14/S15 activate operation |
| AE04 | Requirements/readiness | S13/M2/M5 establish readiness |
| AE05 | Context | S13/M2/S01–08 relevant authorized inputs |
| AE06 | Capability execution | S13/domains/M2–M5 actual functionality |
| AE07 | Quality/recovery | S13/M5/S21/S22 validate and recover |
| AE08 | Communication | S14/S15/M4/M5 grounded results |
| AE09 | Persistence/continuity | S13–22 as applicable |
| AE10 | Customer evolution | S19/M2/M5/domain owners outcome evidence |
These supplement, not replace, D04-R1's twelve combined intelligence sublayers. All five tabs use approved operations, direct or coordinated, with shared intelligence and authoritative domains. Outfit creation may start from Home daily objective, Discover inspiration, Stylist request or My Looks resources where approved. Preserve distinct objectives (recreation versus daily generation).

## 6. End-to-end interview scenario
Illustrative established customer: classic preference, saved look, owned-only requirement; navy shirt, white T-shirt, beige chinos, black jeans, brown loafers, white sneakers.
| Stage | Owner | Input → processing → output |
|---|---|---|
| 1 Home | S15 | Identity/current info → retrieve context and intentions → relevant Home |
| 2 Request | S14/S04 | Interview request → interpret and establish owned-only intention → structured task |
| 3 Activation | S13 | Objective/definition → resolve I04 requirements → workflow |
| 4 Readiness | S13/M2 | Preferences/resources/occasion → assess dress code and sufficiency → ready or clarify |
| 5 Knowledge | M3 | Concepts/context/attributes → applicable compatibility/formality → grounded knowledge |
| 6 Decision | M4 | Six items/requirements/knowledge → generate, hard-filter, evaluate → solution or none |
| 7 Validation | M5 | Candidate/resources/evidence → ownership, suitability, consistency, explanation checks → pass or correction |
| 8 Communication | S14/S13 | Validated decision → approved presentation → actionable assistance |
| 9 Save/select | S16 | Explicit action → persist status → confirmed record |
| 10 Wear confirmation | S17–19/M2/M5 | Actual execution/feedback → record evidence and update appropriate understanding → future assistance |
Branches: unknown dress requirement → clarify when material; mandatory formal suit → no valid owned-only solution in this example; business casual acceptable and navy shirt/chinos/loafers available → candidate eligible if all applicable quality checks pass; removed item → retrieve and re-evaluate; quality failure → correction or controlled failure. Not universal interview rules or measured results. Workflow completion is distinct from real-world preparation.

## 7. Cross-tab continuity
Identity S01; intention S04; workflow S13; conversation S14; Home representation S15; runtime/navigation S22; saved/selected look S16. No unrestricted global state. Handoff contract: authorized customer U001, source Discover, approved Stylist destination, reference H014, objective evaluate suitability, eligible workflow or new authorized task, constraints, context version, reference validity and approved return behavior. Transfer relevant references, not entire profile/conversation.
Example: Discover selects hairstyle → Stylist establishes evaluation objective → S13 coordinates M2–M5 → My Looks records explicit save/selection → Home retrieves relevant continuation. No mandatory tab sequence.
Changes: hair correction revalidates hairstyle tasks; removed item revalidates owned decisions; persistent preference updates relevant future execution; completed intention stops active use; cancelled workflow cannot unintentionally resume; logout clears protected state; account switch isolates; interruption restores eligible task and refreshes stale inputs. Historical records not silently rewritten.

## 8. Customer lifecycle
| Stage | S13 | S14 | S15 |
|---|---|---|---|
| First opening | Available operations | General assistance | Initial experience |
| Account established | Authorized tasks | Identity context | Available info |
| First task | Requirements | Objective | Relevant assistance |
| Acquisition | Readiness | Necessary questions | Available state |
| Recommendation | Intelligence coordination | Validated explanation | Relevant result |
| Action | Applicable operation | Authorized continuation | Updated domain info |
| Return | Eligible restoration | Conversation continuity | Refresh |
| Improvement | Updated context | Relevant assistance | Authoritative progress |
Preserve six D04-R1 understanding states U0 unknown, U1 identified, U2 task-ready, U3 partial, U4 established, U5 evolving; readiness is task-specific, non-linear. Discover need not require wardrobe; general beard guidance need not require complete profile; owned-only outfit needs appropriate resources.

## 9. Communication contracts
| ID | Producer → consumer | Contract |
|---|---|---|
| AE-C01 | Feature → S13 | Task activation |
| AE-C02 | S14 → S04 | Interpreted intention for authorized establishment |
| AE-C03 | S04 → S13 | Authoritative objective |
| AE-C04 | S13 → M2 | Requirements/context request |
| AE-C05 | M2 → S13 | Readiness/context |
| AE-C06 | S13 → M3 | Knowledge requirements |
| AE-C07 | S13 → M4 | Decision request |
| AE-C08 | M4 → S13/M5 | Result/evidence |
| AE-C09 | M5 → S13 | Quality/consequence |
| AE-C10 | S13 → S14 | Validated result/limitation |
| AE-C11 | S14 → Feature | Context handoff |
| AE-C12 | S15 → S13 | Home workflow activation |
| AE-C13 | S13 → S15 | Result/status |
| AE-C14 | S04 → S15 | Intention |
| AE-C15 | S18 → S15 | Progress summary |
| AE-C16 | S01/S23 → execution | Authorization/account lifecycle |
| AE-C17 | Domain owners → consumers | Authoritative changes |
| AE-C18 | S22 → S13–15 | Restoration/refresh |
| AE-C19 | S21 → S13 | Integration result |
| AE-C20 | S19 → M2/M5/consumers | Outcome evidence |
Preserve existing D04 contracts. Each applicable contract preserves authorization, objective, authority, version, status and failure information. Mutations prevent duplicate effects; failed reads are not confirmed absence. D06 determines direct calls, APIs, events or references.

## 10. Providers
S13–15 → domain/intelligence capabilities → S21 controlled adapters → providers. Language understanding: structured interpretation/validation; generation: faithful explanation; vision: supported observations with uncertainty/privacy; knowledge retrieval: eligibility/grounding; visual references: provenance/rights; external context: freshness/applicability. Provider output never establishes ownership or suitability independently. No specific model/provider approved. Isolate failures: independent wardrobe and saved-look operations continue if dependencies available; approved manual paths remain usable after vision failure. No uncontrolled retries or unauthorized alternate-provider disclosure.

## 11. Failure and recovery
| Failure | Coordination | Consequence |
|---|---|---|
| Ambiguity | S14/S13 | Clarify |
| Missing info | S13/M2 | Progressive acquisition |
| Cancellation | S13/S04 | Terminate eligible task |
| Changed objective | S14/S04/S13 | Updated task |
| No solution | M4/S13/S14 | Limitation |
| Invalid result | M5/M4/S13 | Reject or bounded correction |
| Stale daily look | S15/S13/M5 | Revalidate |
| Failed wardrobe retrieval | S05/S13/S15 | Unavailable state |
| Timeout | S21/S13 | Bounded recovery |
| Network interruption | S22/S13 | Restore eligible execution |
| Conversation interruption | S14/S22 | Restore context |
| Persistence failure | Owner/S20 | No false success |
| Duplicate action | S13/owner | Prevent duplicate effects |
| Account mismatch | S01/S23 | Block |
| Partial Home failure | S15 | Preserve unaffected functions |
| Repeated failure | S13/S24 | Controlled termination and evidence |
Severity: critical cross-account exposure → block/security response; blocking mandatory violation → reject; material missing essential info → clarify/recover/limit; partial progress failure → isolate; minor optional explanation gap → continue only if core requirements met.
Recovery examples: interrupted generation → suspend/recover and refresh; lost save response → check authoritative status before retry; removed item → invalidate current eligibility and re-evaluate; unavailable AI → authorized suitable fallback or limitation; account change → stop prior protected execution. Correctness before convenience.

## 12. Efficiency
Eight dimensions: activation, customer interaction, context, intelligence, provider, Home loading, continuity, recovery. Avoid unnecessary steps/questions/data/model calls, reuse eligible results, coordinate independent operations, prevent duplicate work. Example independent retrieval times: customer context 350 ms, intention 200 ms, progress 450 ms, composition 100 ms. Sequential = 350+200+450+100 = 1100 ms. Concurrent = max(350,200,450)+100 = 550 ms. Illustrative saving 550 ms (50%); assumes independence, capacity and negligible overhead, not measured performance. Concurrency only when dependencies, resource limits and consistency permit. Avoid regenerating every Home visit, AI for basic save, entire historical dataset for Stylist, global recomputation for unrelated preference, workflow restart on tab switch, duplicate committed effects, independent S18 calculations. D08 defines budgets and limits.

## 13. Preliminary feature integration
| Feature | S13 | S14 | S15 |
|---|---|---|---|
| Home initialization | Conditional | Not inherent | Primary |
| Today's Look | Decision coordination | Conditional assistance | Primary |
| Intentions | Relevant execution | Interpretation | Presentation |
| Quick assistance | Activation | Destination-dependent | Entry |
| Discover Trending | Conditional | Handoff | Not inherent |
| Discover For You | Conditional personalization | Handoff | Not inherent |
| Find My Hairstyle | Recommendation | Guidance/explanation | Approved entry |
| Beard guidance | Applicable workflow | Guidance | Approved entry |
| Outfit Builder | Generation | Applicable assistance | Approved entry |
| Scan My Outfit | Evaluation | Communication | Conditional entry |
| Wardrobe | Conditional | Conditional | Resource changes |
| Saved Looks | Basic/coordinated | Handoff | Relevant summary |
| Selected Looks | Action coordination | Conditional guidance | Continuation |
| Action/maintenance | Coordination | Guidance | Intention/progress |
| Style Progress | Conditional | Conditional explanation | Summary |
| Profile/preferences | Conditional update | Authorized acquisition | Refresh |
D05 determines exact mandatory participation and approved entry points.

## 14. Evaluation and acceptance
S13: routing, requirements, completeness, state, recovery, duplicate prevention. S14: interpretation, clarification efficiency, context, explanation faithfulness, handoff. S15: relevance, freshness, daily consistency, progress accuracy, isolation. Combined: end-to-end success, continuity, responsiveness, authorization, customer effort, outcome support. Five levels: subsystem, system, combined execution, feature through approved UI, customer lifecycle.
| ID | Scenario | Expected |
|---|---|---|
| AE-T01 | New Home | Useful initial experience |
| AE-T02 | General fashion question | No unnecessary acquisition |
| AE-T03 | Personalized hairstyle | Correct readiness/workflow |
| AE-T04 | Empty owned wardrobe | Honest limitation |
| AE-T05 | Valid owned outfit | Grounded validated result |
| AE-T06 | No candidate | Explicit no solution |
| AE-T07 | Removed item | Revalidate current decision |
| AE-T08 | Preference correction | Relevant future update |
| AE-T09 | Interruption | Preserve eligible state |
| AE-T10 | Return to unfinished task | Restore/revalidate |
| AE-T11 | Double save | No unintended duplicate |
| AE-T12 | Provider failure | Controlled recovery/limitation |
| AE-T13 | Account change | Isolation |
| AE-T14 | Discover-to-Stylist | Reference/objective preserved |
| AE-T15 | Progress unavailable | No fabrication; isolate failure |
| AE-T16 | Valid daily look | Reuse |
| AE-T17 | Stale daily look | Revalidate/replace |
| AE-T18 | M5 blocks | Invalid result not delivered |
| AE-T19 | Persistence fails | No false confirmation |
| AE-T20 | Actual action confirmed | Distinct outcome evidence |
Expected tests, not executed results.

## 15. Architectural safeguards
| ID | Rule |
|---|---|
| AE-R01 | Preserve actual objective. |
| AE-R02 | S13 owns coordination, not domains or algorithms. |
| AE-R03 | S14 reuses shared decision intelligence. |
| AE-R04 | S15 has no separate customer model or engine. |
| AE-R05 | Basic operations avoid unnecessary intelligence. |
| AE-R06 | Requirements task-specific. |
| AE-R07 | Reuse relevant authorized reliable information. |
| AE-R08 | Never fabricate missing information. |
| AE-R09 | Temporary conversation not silently persistent. |
| AE-R10 | Mandatory constraints survive branches/handoffs. |
| AE-R11 | Enforce M5 blocking consequences. |
| AE-R12 | Coherent authorized state transitions. |
| AE-R13 | Bounded retries and duplicate-effect prevention. |
| AE-R14 | Safe eligible restoration. |
| AE-R15 | Revalidate stale customer/resource information. |
| AE-R16 | Providers cannot bypass authority. |
| AE-R17 | No false success. |
| AE-R18 | Delivery, selection and execution distinct. |
| AE-R19 | Home progress originates from S18. |
| AE-R20 | Isolate independent failures. |
| AE-R21 | Account change invalidates protected prior context. |
| AE-R22 | Traceability without unnecessary sensitive retention. |
| AE-R23 | Efficiency preserves correctness/quality. |
| AE-R24 | Approved UI/UX unchanged. |

## 16. Responsibility separation
S01 identity; S02 profile; S03 appearance; S04 intention; S05 wardrobe; S06 knowledge; S07 visual references; S08 discovery; S09/M2 customer understanding; S10/M3 fashion interpretation; S11/M4 decisions; S12/M5 quality; S13 execution; S14 conversation/assistance; S15 Home; S16 looks; S17 actions/maintenance; S18 progress; S19 outcomes. Hairstyle example: S14 interprets, S04 intention, S13 coordinates, S03 attributes, M2 context, M3 knowledge, M4 evaluation, M5 validation, S14 communicates. S16 selection, S17 barber plan, S19 confirmed haircut evidence, S18 progress, M2/M5 appropriate learning. No competing truth.

## 17. Approval and limitations
26 subsystem definitions (10+9+7), 16 dimensions each, 12 states, 10 combined layers, 20 contracts, 24 safeguards, 20 acceptance scenarios. Existing system responsibilities, D02-R1, D04-R1 and UI/UX preserved. Detailed definitions and scenarios approved by founder; original registry reconciliation remains unverified. Interactive examples converted into textual scenarios and calculations; this is a consolidated substantive specification rather than verbatim transcript. No repository edits, implementation or tests performed.

## 18. Progress and next stage
15/24 systems functionally defined (62.5%); 4/8 packages approved (50%); 129 elaborated responsibilities across R1.1–R1.4, not verified original registry count. These measure definition, not implementation. Repository destination: `docs/expected_product/systems/04_APPLICATION_EXECUTION.md`.
Next D03-R1.5: S16 Looks Management, S17 Action & Maintenance, S18 Style Progress, S19 Feedback & Outcomes. Then R1.6 technical foundation, R1.7 production foundation, R1.8 combined architecture.
