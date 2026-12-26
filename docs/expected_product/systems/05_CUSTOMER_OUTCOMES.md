# D03-R1.5 — Complete Customer Outcomes Functional Architecture

Status: Founder approved for expected-product definition. No implementation authorization.

Preserves D02-R1, D04-R1, D03-R1.1–R1.4 and all approved UI/UX, placement, navigation and interactions. The four system boundaries are established; detailed subsystem identifiers, contracts, lifecycle dimensions and acceptance criteria are approved functional elaborations, not a verified reproduction of the original D03 registry. Physical schemas and APIs remain D06 work; exact operational targets remain D08 work. Numerical examples are illustrative, not approved production scoring formulas.

## 1. Customer improvement cycle

Understand (M2/M3) → decide (M4/M5) → select (S16) → execute (S17) → evaluate (S18/S19) → learn (M2/M5). This is conditional, not a mandatory sequence or tab journey. Recommendation means a potential solution; selection means customer choice; execution means actual action; outcome means evidence of what happened; improvement means evidence toward a defined goal. Saving a haircut is not selecting it; selecting it is not receiving it; receiving it is not satisfaction.

## 2. S16 — Looks Management

### 01. Identity and purpose
Maintain appearance inspiration, selected solutions, tried looks and lifecycle information across Discover, Stylist, Outfit Builder, Today's Look, Wardrobe and My Looks. Supported appearance types include hair, beard, clothing combinations and complete outfits.
### 02. Customer problem and contribution
Preserve useful inspiration, reasons for selection and actual trial history so customers can revisit and act on decisions without confusing inspiration with ownership.
### 03. Responsibilities and boundaries
Own customer look records, saved associations, selection, tried representation, lifecycle, relationships, retrieval and consistency. S05 owns wardrobe, S06 knowledge, S07 external visuals, M4 decisions, S17 actions, S19 outcome evidence and S18 progress. Never fabricate execution evidence.
### 04. Inventory
Eight responsibilities S16.01–08, defined below.
### 05. Individual subsystem functionality
| ID / responsibility | Input | Processing | Output | Rule and example |
|---|---|---|---|---|
| S16.01 Look representation | Authorized reference, solution, visual or validated decision | Establish stable identity, type, sources and components | Structured look | Distinguish inspiration, generated solution and actual appearance; e.g. navy shirt, beige chinos, brown loafers. |
| S16.02 Saved inspiration | Explicit save/unsave, eligible reference | Validate authorization and eligibility; maintain association | Confirmed saved state | Save does not establish ownership, selection or execution; e.g. save Discover hairstyle. |
| S16.03 Selected look | Explicit choice, eligible look, intention | Maintain selection and decision relationship | Selected look | Never auto-select a recommendation; e.g. choose one of three haircuts. |
| S16.04 Tried look | Explicit trial or qualifying S17/S19 evidence | Associate trial and provenance | Tried representation | View/save/select is not trial; e.g. reported outfit wear. |
| S16.05 Status and lifecycle | Actions, references, events, evidence | Maintain valid states and current/history distinction | Coherent lifecycle | Preserve historical wear even if component removed. |
| S16.06 Relationships | Look, wardrobe, visual, concept, decision, action IDs | Validate relationships and account isolation | Traceable links | No external-to-owned conversion without authorized acquisition; e.g. link three owned items and inspiration. |
| S16.07 Retrieval and history | Authorized customer, scope, category/status | Retrieve relevant records and availability | Collection/detail | Historical records do not imply current usability. |
| S16.08 Consistency | Resource changes, rights withdrawal, corrections, lifecycle | Identify affected links and refresh eligibility | Consistency/revalidation | No silent historical rewrite or component substitution. |
### 06. Inputs
S01 identity; S04 intention; S05 owned items; S06 concepts; S07 visuals; S08 discovery context; M4 decision/explanation; M5 quality; explicit customer actions; S17/S19 trial evidence. Not all are required for each operation.
### 07. Processing and rules
Illustrative lifecycle: possibility → saved → selected → action preparation → tried → outcome → history/ongoing use. Stages can be skipped. Independent logical dimensions: saved/not saved; selected/not selected/superseded; trial absent/tried; feasibility feasible/conditional/unavailable/unknown; outcome absent/available; lifecycle active/historical/removed. Not a single mandatory status field or physical schema.
### 08. Outputs
Look records, associations, selection, trial, components, history and feasibility. Example L001/U001 complete outfit, validated Outfit Builder decision D001, W001/W014/W022, saved and selected, one confirmed wear, feasibility requires revalidation, outcome O001.
### 09. Ownership and lifecycle
Unsave, deselect, remove and delete are distinct. Removing a saved association does not automatically erase independent execution history. S16 owns representation, not underlying resources or outcomes. D06 defines retention/deletion.
### 10. Internal coordination
.01+.06 identity and links; .02–03 inspiration and selection; .04–05 trial/lifecycle; .07 retrieval; .08 consistency.
### 11. Dependencies
S01/S23 authorization; S04–08 domain references; M4/M5 decisions; S13/S14 assistance; S17/S19 evidence; S20–22 persistence/runtime.
### 12. Shared intelligence
Basic save/retrieval needs no AI. Suitability and recreation use applicable M2–M5 and S05. Revalidation uses M2/M4/M5 and M3 as needed. M2 may interpret repeated selections as evidence, not confirmed permanent preferences.
### 13. New and returning customers
New: approved empty state; first save/selection independently recorded; trial only with evidence. Returning: retrieve relevant history, refresh feasibility after resource change, preserve history after preference change, apply approved removal semantics.
### 14. Failure and recovery
Failed save: no false confirmation; duplicate: prevent duplicate association; missing visual: permitted metadata/unavailable state; rights withdrawn: stop unauthorized display; item removed: revalidate; invalid links: reject/repair; missing trial: no tried state; unauthorized: block; incomplete history: preserve uncertainty.
### 15. Acceptance
Distinguish inspiration/recommendation/selection/trial; authorized relationships; no false ownership; accurate history and provenance; resource-change handling; duplicate prevention; frozen My Looks UX.
### 16. Extensibility
Additional approved appearance types and richer retrieval without duplicate wardrobe/catalogue/decision engine. No public sharing, social feeds, shopping or new sections authorized.

## 3. S17 — Action & Maintenance
### 01. Identity and purpose
Turn decisions into practical actions and ongoing appearance maintenance.
### 02. Customer problem and contribution
Bridge professional terminology, garment preparation, styling and maintenance gaps so recommendations become actionable.
### 03. Responsibilities and boundaries
Own action plans, barber/grooming guidance representation, outfit preparation, maintenance, completion and lifecycle. Do not own original decisions, professional execution, medical diagnosis, wardrobe, knowledge, satisfaction or progress. No guarantee of professional results.
### 04. Inventory
Seven responsibilities S17.01–07.
### 05. Individual subsystem functionality
| ID / responsibility | Input | Processing | Output | Rule and example |
|---|---|---|---|---|
| S17.01 Action plan | Objective, eligible decision, requirements, knowledge | Establish steps, prerequisites, dependencies, completion conditions | Action plan | No infeasible action presented as ready; haircut plan. |
| S17.02 Hairstyle/barber guidance | Selected hair, verified reference, appearance, eligible professional knowledge | Translate characteristics into grounded communication and preparation | Barber guidance | No invented precise measurements or guarantees; textured top and shorter sides. |
| S17.03 Beard/grooming guidance | Objective, appearance, eligible knowledge | Determine supported steps and limitations | Practical guidance | No unsupported treatment or unsafe procedures; short beard care. |
| S17.04 Outfit execution | Selected outfit, owned resources, occasion | Verify feasibility and preparation | Execution information | Generated is not worn; prepare tomorrow's garments. |
| S17.05 Maintenance | Current/selected appearance, knowledge, preferences, constraints | Determine activities and conditional timing | Maintenance guidance/approved plan | No universal invented schedule or unapproved notifications; hair growth affects upkeep. |
| S17.06 Completion | Explicit confirmation or qualifying evidence | Validate action, record full/partial completion, communicate to S19 | Completion state | Completion is not satisfaction; haircut differs from reference. |
| S17.07 Lifecycle | Action state, changed intention/resources/decision, completion | Maintain transitions, cancellation, supersession, interruption, history | Current/historical action | Never auto-complete cancelled/expired actions; replace plan after shirt unavailable. |
### 06. Inputs
S04 objective; S16 selection; S03/M2 appearance; S05 resources; S06/M3 practical knowledge; S07 visual; M4/M5 validated decision; S13 workflow; customer confirmation; S19 evidence. Action readiness is separate from recommendation readiness.
### 07. Processing and rules
Eligible decision → practical requirements → ready guidance or resolve prerequisites/communicate limitation → real-world action → completion/outcome → maintenance. Logical states: proposed, planned, ready, in progress, partially completed, completed, blocked, cancelled, superseded, expired. Completion requires evidence; states are internal, not new UI controls. Exact transitions deferred D06.
### 08. Outputs
Plans, instructions, maintenance guidance, readiness limitations, completion records and execution references. Textured crop example: selected reference, grounded textured top/shorter sides, validated suitability, discuss adaptation to actual hair and growth, reviewed maintenance; exact lengths and achievable result require professional assessment.
### 09. Ownership and lifecycle
S17 owns plans/state; S16 selection; S05 resources; S19 outcome evidence; S18 progress. Distinct recurring maintenance occurrences should not overwrite a single completion.
### 10. Internal coordination
.01 establish plan; .02–04 domain guidance; .05 maintenance; .06 completion; .07 continuity.
### 11. Dependencies
S03–07, M2–5, S13/S14, S16, S19, S18. Real-world professionals external; no booking/payments/provider marketplace.
### 12. Shared intelligence
Retrieve valid plan without unnecessary AI; M3 and applicable M2/M4/M5 generate guidance; M2/M4/M5 assess feasibility; applicable M2–5 adapt maintenance; explicit completion is domain operation; M2/M5 learn via S19. Preserve knowledge eligibility gates.
### 13. New and returning customers
New general guidance; selected hair enables preparation; incomplete information conditional/clarify; returning restore eligible unfinished actions; confirmation records completion; dissatisfaction separate; changed objective revalidate/supersede; ongoing maintenance retrieve applicable guidance.
### 14. Failure and recovery
Missing knowledge no invention; unavailable look resolve/re-evaluate; removed item revalidate; duplicate completion prevent; partial preserve; professional result differs capture actual; uncertain maintenance disclose; failed persistence no confirmation; expired no silent reactivation.
### 15. Acceptance
Grounded feasible guidance, selected-look relationships, maintenance, planned/actual distinction, accurate completion, no false success, prerequisite changes and qualifying S19 evidence.
### 16. Extensibility
Reusable action types and maintenance knowledge; no autonomous bookings, purchases, treatment, new reminders or marketplaces.

## 4. S18 — Style Progress
### 01. Identity and purpose
Represent meaningful development from defined goals, actual activities and qualifying outcomes; authoritative progress for Home and Me.
### 02. Customer problem and contribution
Help customers understand decision development, actual improvement and maintenance rather than reward app usage.
### 03. Responsibilities and boundaries
Own improvement goals, definitions, habit progress, journey, calculation and consistency. Not identity, recommendations, raw resources, action completion, feedback or attractiveness judgment. No arbitrary score of attractiveness or worth.
### 04. Inventory
Six responsibilities S18.01–06.
### 05. Individual subsystem functionality
| ID / responsibility | Input | Processing | Output | Rule and example |
|---|---|---|---|---|
| S18.01 Goals | Explicit objectives, profile, approved definitions | Establish goals, criteria, lifecycle | Customer goal | No invented goals or permanent goal from temporary occasion; everyday workwear. |
| S18.02 Habits/activities | Qualifying activities, completion, definitions | Identify eligible distinct occurrences and relevance | Habit/activity representation | App openings not automatically appearance habits; confirmed outfit preparation. |
| S18.03 Overview | Goals, calculated progress, activities, outcomes | Compose accurate approved summaries | Authoritative summary | Unknown not zero/failure. |
| S18.04 Journey | Chronological activities, decisions, milestones, corrections, outcomes | Maintain coherent development | Traceable journey | Historical decision not actual improvement; explore/select/haircut/report. |
| S18.05 Calculation | Approved definition, eligible evidence, criteria, period | Versioned explainable bounded calculation | Measure, basis, availability | No arbitrary weights or duplicates; three of five milestones. |
| S18.06 Synchronization | New/corrected evidence, goal changes, versions, consumer requests | Recalculate affected measures, invalidate stale summaries | Consistent progress | Home/Me must not calculate conflicting progress; withdrawn completion. |
### 06. Inputs
S18 goals with S02/S04 context; S16/M4 decisions; S17 completion; S19 outcomes; S05 relevant activities; owner corrections; approved definitions and measurement period.
### 07. Processing and rules
Logical dimensions: understanding, decision development, practical execution, maintenance consistency, outcome improvement. No universal score or new UI sections. App open establishes usage; view exposure; save possible interest; selection decision; haircut reported execution; satisfaction subjective outcome; maintenance qualifying only when evidenced; correction revised evidence. Activity may qualify for a specific goal without proving general improvement.

Illustrative workwear goal: establish objective; identify suitable owned resources; select feasible outfit; confirm wear; review outcome. First three complete = 3/5 × 100 = 60%. Equal weights illustrative only. Each measure requires definition, eligible evidence, denominator/target, period, version and correction behavior. Missing valid denominator/evidence means unavailable or limited.
### 08. Outputs
Goals, activities, habits, measures, milestones and summaries. Example: workwear 3/5 = 60%; weekly preparation 3/4 = 75%; haircut action 1/1 = 100%; haircut satisfaction not reported. Independent measures, not UI redesign.
### 09. Ownership and lifecycle
S18 owns definitions, goal relationships and derived progress. S17/S19 own evidence. Recalculate instead of changing evidence to fit previous result. Completion, cancellation, revision and expiry distinct.
### 10. Internal coordination
.01 goals; .02 activities; .04 chronology; .05 calculation; .03 summaries; .06 synchronization.
### 11. Dependencies
S02/S04 objectives, S05/S16 relationships, S17/S19 evidence, S15/Me consumers, M2/M5 intelligence, S20–24 infrastructure.
### 12. Shared intelligence
M2 uses relevant goals/evidence; M5 evaluates product contribution; M3/M4 support subsequent decisions. Approved explainable rules calculate progress, not invented LLM scores.
### 13. New and returning customers
No goals: initial/unavailable; first goal criteria; first action qualifying contribution; returning authoritative progress; changed goal revise/supersede; correction recalculate; absence not deterioration; completion preserve achievement/history.
### 14. Failure and recovery
Missing evidence unknown/limited; duplicate prevent; invalid denominator no percentage; changed definition versioned recalculation; withdrawn evidence recalculate; stale Home refresh; retrieval failure no invented zero; conflicts resolve/preserve uncertainty; unauthorized block.
### 15. Acceptance
Supported explainable measures, activity vs improvement, deduplication, corrections, Home/Me consistency, no unsupported appearance scoring.
### 16. Extensibility
Additional approved goals/habits/measures without redesign. No leaderboards, social comparison, attractiveness rankings or arbitrary gamification/scoring.

## 5. S19 — Feedback & Outcomes
### 01. Identity and purpose
Authoritative customer feedback and outcome evidence for understanding actual responses, actions and objective satisfaction.
### 02. Customer problem and contribution
Avoid repeated unsuitable recommendations and false assumptions that generation means success.
### 03. Responsibilities and boundaries
Own feedback, decision responses, execution outcomes, satisfaction, classification, history and evidence delivery. S02 owns persistent preferences; S03 appearance; M2 derived understanding; M4 algorithms; S06 knowledge publication; S18 progress. No autonomous training or unrestricted profiling.
### 04. Inventory
Seven responsibilities S19.01–07.
### 05. Individual subsystem functionality
| ID / responsibility | Input | Processing | Output | Rule and example |
|---|---|---|---|---|
| S19.01 Acquisition | Explicit feedback, authorized interaction, context | Capture event, subject, source, time, authorization | Traceable evidence | No fabricated/unrelated collection; outfit too formal. |
| S19.02 Decision feedback | Decision ID, response, task context | Associate acceptance/rejection/selection/correction | Decision-specific record | One rejected outfit not rejection of every component; comfort concern. |
| S19.03 Execution outcome | Action, reported execution, result, authorized evidence | Distinguish attempted/partial/completed/unsuccessful | Real-world outcome evidence | Self-report distinct from independent verification; haircut differs. |
| S19.04 Satisfaction | Explicit response, subject, explanation | Preserve subjective response and context | Satisfaction evidence | No inference from clicks/save/completion/silence; looks good but uncomfortable. |
| S19.05 Classification | Raw evidence, source, subject, rules | Classify type, polarity, scope, reliability, explicitness, learning relevance | Structured classification | Preserve uncertainty; too formal for party is situational. |
| S19.06 History | Feedback, outcomes, corrections, lifecycle, retrieval | Maintain history, correction links, validity | Authorized history | No silent rewrite or excessive retention; corrected satisfaction report. |
| S19.07 Intelligence integration | Eligible evidence, context, trace, learning requirements | Deliver to M2/M5 and authorized consumers | Learning input/quality issue | No direct publication, policy change or constraint override; repeated comfort feedback. |
### 06. Inputs
Authorized customer, unique event identity, subject, decision/action references, actual response, source/provenance, context, timing/version, consent/permitted use.
### 07. Processing and rules
| Evidence class | Example | Permitted interpretation |
|---|---|---|
| Exposure | View hairstyle | Encountered |
| Exploration | Open classic outfits | Possible interest |
| Save | Save textured crop | Possible preference signal |
| Selection | Choose hairstyle | Explicit decision |
| Rejection | Reject outfit | Negative response to that decision |
| Correction | Confirm hair type | Route to S03 |
| Execution | Report wear | Customer-reported action |
| Satisfaction | Comfortable outfit | Subjective contextual outcome |
| Maintenance | Confirm care activity | Relevant habit evidence |
| Goal outcome | Achieve defined objective | Potential progress contribution |
Scope: decision, occasion, item/style, category, persistent preference or product quality. Broader inference requires evidence. No new tracking or feedback UI authorized.

Interpretation scenarios: three classic saves → possible interest, not classic-only; too formal tonight → re-evaluate current formality, not permanent dislike; generally prefer loose comfortable clothing → authorized S02 update, not hard exclusion; wore yesterday → associate execution, not satisfaction; haircut looks good/easy care → contextual positive outcome, not universal suitability; hair wavy not straight → S03 correction, M2 refresh and revalidation, not stale truth.
### 08. Outputs
Feedback, classified evidence, execution, satisfaction, correction relationships, learning inputs and quality signals. Example O001/U001/D001/L001/A001: workplace outfit worn (self-report), positive appearance, negative comfort, no established general preference, active subject to correction. Preserve mixed outcomes separately.
### 09. Ownership and lifecycle
S19 owns evidence; S02/S03 confirmed information; M2 derived understanding. Acquire → validate → classify → persist → authorized retrieve/use → correct/expire/delete. Corrections invalidate affected conclusions.
### 10. Internal coordination
.01 acquisition; .02–04 meaning; .05 scope/reliability; .06 history; .07 learning inputs.
### 11. Dependencies
S01/S23 authorization; S02–04 context; M4/M5 trace; S16/S17 references; S18 consumption; S20–24 infrastructure/privacy.
### 12. Shared intelligence
S19 → M2 customer learning and M5 quality learning. M5 → controlled M4 improvements and reviewed S06/M3 knowledge improvements. Preserve all three D04-R1 cycles. No autonomous training/publication; review, evaluation and authorization required.
### 13. New and returning customers
No history no invented preference; first save weak signal; explicit preference route to owner; repeated consistent evidence assess contextual strength; conflicts preserve uncertainty; long absence assess freshness; correction update derived understanding; withdrawal apply privacy/deletion.
### 14. Failure and recovery
Failed submission no confirmation; duplicate prevent; missing decision resolve/limit attribution; ambiguity clarify/preserve; conflicts retain context; incorrect inference reverse; learning outage preserve eligible evidence for authorized processing; unauthorized block; unsupported knowledge review only.
### 15. Acceptance
Accurate authorized evidence, behavior vs explicit distinction, context/provenance, execution vs satisfaction, corrections, deduplication, appropriate learning and no unauthorized autonomous change.
### 16. Extensibility
Additional approved evidence and interpretation without duplicate customer model. No surveillance, hidden sensitive profiling, autonomous production training or automatic publication.

## 6. Combined functional sublayers
| ID | Layer | Participants and responsibility |
|---|---|---|
| CO01 | Appearance representation | S16 + S05–07: identity and references |
| CO02 | Inspiration retention | S16 + S08: exploration retention |
| CO03 | Decision continuity | S16 + M4/M5 + S04: selected solutions |
| CO04 | Action readiness | S17 + M2–5: practical feasibility |
| CO05 | Execution guidance | S17 + S06/M3 + S14: grounded assistance |
| CO06 | Action completion | S17 + S19: qualifying evidence |
| CO07 | Maintenance continuity | S17 + S16 + S19: ongoing care |
| CO08 | Outcome understanding | S19 + M2/M5: actual results |
| CO09 | Goal development | S18 + S02/S04: meaningful objectives |
| CO10 | Progress calculation | S18 + S17/S19: evidence-based measures |
| CO11 | Customer continuity | S13–19 + S20–22: cross-feature state |
| CO12 | Controlled improvement | S19 + M2–5 + S06: governed learning |

Architecture families: S01–04 customer foundation; S05–08 appearance; S09–12 intelligence; S13–15 execution; S16–19 outcomes; S20–24 technical and production foundation. Communication conditional and direct where authorized, not a mandatory pipeline.

## 7. Combined scenarios
### A. Hairstyle transformation
Professional, easy-maintenance hairstyle objective. S07/S08 retrieve eligible inspiration; S16 saves without suitability assumption; S13/S14 and M2–5 evaluate using relevant appearance and eligible knowledge; S16 records explicit selection; S17 prepares grounded barber guidance; customer receives haircut externally; S17/S19 capture self-reported completion and result; S19 captures appearance and maintenance satisfaction separately; S18 calculates qualifying goal contribution; M2/M5 interpret evidence without automatic preference/knowledge rewrite.
### B. Owned outfit lifecycle
Navy shirt, beige chinos, brown loafers: M4 generates using current owned resources; M5 validates; S16 saves and explicitly selects; S17 checks feasibility and prepares; customer wears; S17/S19 record wear; S19 satisfaction; S18 qualifying progress; M2/M5 learn. If shirt removed, S05 updates availability, S16 preserves historical look and revalidates current feasibility, S17 revalidates unfinished preparation, S15 refreshes affected Today, M4 evaluates alternatives when requested. Prior wear remains historical evidence.
### C. Dissatisfaction after execution
| Reason | S19 classification | M2 interpretation | M5 assessment |
|---|---|---|---|
| Uncomfortable | Contextual comfort dissatisfaction | Relevant comfort preferences without overgeneralization | Were comfort requirements considered? |
| Too formal | Occasion suitability issue | Applicable occasion requirements | Context and formality reasoning |
| Shirt fit poor | Reported fit issue | Coordinate owner correction | Attribute reliability and fit assumptions |
| Disliked style | Negative overall decision response | Possible preference, clarify ambiguity | Relevance and explanation grounding |
S18 preserves actual execution and counts it only toward qualifying execution goals, not automatic successful appearance outcome.

## 8. Learning and improvement
Initial customer has little evidence; exploration provides possible interests; explicit preferences provide confirmed information; selection/trial adds decision/execution evidence; outcomes can establish more relevant understanding. D04-R1 six understanding states remain governing; understanding can decrease after correction/staleness. No universal maturity score. Explicit preferences S02, appearance correction S03, current task S04, behavioral inference M2, historical selection decision evidence, execution practical evidence, satisfaction contextual outcome, product deficiencies M5. Mandatory constraints/current requirements override inferred historical preferences. Update only affected dependencies; correcting one shirt fit must not trigger unrelated hairstyle/knowledge/progress recomputation.

## 9. Customer lifecycle
| Stage | S16 | S17 | S18 | S19 |
|---|---|---|---|---|
| First opening | Initial | No invented plans | No invented progress | No invented history |
| Exploration | Save | General guidance | Goal support | Authorized interest |
| Decision | Selection | Preparation | Qualifying milestone | Decision response |
| Execution | Tried | Completion | Qualifying action | Actual outcome |
| Returning | History | Restore eligible actions | Current progress | Relevant evidence |
| Maintenance | Current looks | Guidance | Habit contribution | Maintenance outcomes |
| Correction | Update links | Revalidate | Recalculate | Correct evidence |
| Changed objective | Preserve history | Supersede | Revise goal | Contextual history |

## 10. Authority and continuity
S01 identity; S02 persistent preferences; S03 appearance; S04 intention; S05 owned garment; S06 knowledge; S07 external visual; S08 discovery context; M2 derived understanding; M3 applicable fashion intelligence; M4 decision/trace; M5 quality finding; S13 workflow; S14 conversation; S15 Home coordination; S16 saved/selected look; S17 plan/completion; S18 goal/progress; S19 feedback/outcome. S20 infrastructure not competing owner.

Discover retains inspiration; Stylist evaluates and supports selection; My Looks maintains looks/actions/history; Me represents customer/progress; Home coordinates daily assistance. Same authoritative S18 progress for Home and Me; same relevant selection for Stylist and My Looks. No new navigation.

Changes: unsave updates association; changed selection updates unfinished action; removed garment revalidates current looks/actions; corrected completion updates evidence/progress; withdrawn feedback applies privacy/correction/deletion and derived updates; changed goal recalculates/supersedes; knowledge change revalidates affected active guidance; rights withdrawal prevents unauthorized display while preserving permitted history.

## 11. Communication contracts
| ID | Producer → consumer | Information |
|---|---|---|
| CO-C01 | S08 → S16 | Authorized inspiration save |
| CO-C02 | M4/M5 → S16 | Validated decision reference |
| CO-C03 | Customer → S16 | Explicit selection |
| CO-C04 | S05 → S16 | Resource availability change |
| CO-C05 | S07 → S16 | Visual eligibility/availability |
| CO-C06 | S16 → S17 | Selected look/action context |
| CO-C07 | S04 → S17 | Objective/constraints |
| CO-C08 | M2 → S17 | Customer context/readiness |
| CO-C09 | M3 → S17 | Practical knowledge |
| CO-C10 | M4/M5 → S17 | Validated decision/limitations |
| CO-C11 | S17 → S19 | Execution/completion evidence |
| CO-C12 | S19 → S16 | Trial evidence |
| CO-C13 | S17 → S18 | Qualifying action contribution |
| CO-C14 | S19 → S18 | Outcome evidence |
| CO-C15 | S18 → S15 | Home progress |
| CO-C16 | S18 → Me | Progress representation |
| CO-C17 | S19 → M2 | Eligible learning evidence |
| CO-C18 | S19 → M5 | Outcome/quality evidence |
| CO-C19 | M5 → M4 improvement | Controlled quality findings |
| CO-C20 | M5 → S06/M3 review | Knowledge deficiencies |
| CO-C21 | S19 → S02/S03 | Authorized correction/confirmation |
| CO-C22 | Domain owners → S16–19 | Source changes/invalidation |
| CO-C23 | S13/S22 → S16–19 | Execution/restoration context |
| CO-C24 | S01/S23 → S16–19 | Authorization/privacy/account lifecycle |
All preserve authority, authorization, context, evidence identity, versions and operation status. Physical APIs/events/schemas/transactions deferred D06.

## 12. External providers
Language models compose grounded guidance, never invent instructions/outcomes; vision provides supported observations with uncertainty/consent/validation; visual providers require rights/availability; professional knowledge requires review/eligibility; storage requires isolation/retention/deletion; real-world professionals execute externally without unsupported verification or guarantees. S21 governs access. Draft retrieval does not establish rankability, customer-facing eligibility or recommendation permission. No new provider selection/integration.

## 13. Failure and recovery
Save failure accurate unsaved/uncertain status; missing look no fabricated replacement; removed component revalidate; missing prerequisite readiness limitation; missing knowledge no invention; partial execution preserve; duplicate completion prevent; network-lost feedback recover/check operation before safe retry; uncertain attribution preserve; unavailable progress no invented measure; correction recalculate; learning failure no false success; account switch isolate; privacy change stop unauthorized use; provider outage preserve independent operations. Progress failure must not block valid save; AI outage must not block independent history.

Correction scenarios: withdrawn completion → S17/S19 correct evidence, S16 trial and S18 progress update, M2/M5 reverse unsupported conclusions. Inferred preference correction → S02/M2 authoritative update and relevant re-evaluation. Removed garment → S05/S16/S17 and S15/M4/M5 as applicable; preserve valid wear history. Changed goal → S18/S04 and M2/S15 revise/supersede and preserve valid activities.

## 14. Efficiency and accuracy
Relevant look retrieval without full history; authoritative references instead of uncontrolled copies; reuse valid actions; deduplicate evidence; recalculate affected measures; update relevant learning; avoid AI for basic operations; refresh affected consumers only. Example: five distinct qualifying wear events plus three duplicate deliveries, target ten. Incorrect 8/10=80%; correct 5/10=50%. For count-based goal illustrative bounded percentage = min(100, distinct qualifying count/positive target × 100). Legitimate repeated wears are distinct; only duplicate delivery excluded. D08 exact latency/storage/throughput targets.

## 15. Preliminary feature integration
| Capability | S16 | S17 | S18 | S19 |
|---|---|---|---|---|
| Discover saves | Primary | — | Conditional | Interest |
| Find My Hairstyle | Selection | Guidance | Conditional | Feedback |
| Barber instructions | Reference | Primary | Conditional | Outcome |
| Beard guidance | Conditional | Primary | Conditional | Feedback |
| Outfit Builder | Retention | Preparation | Conditional | Decision feedback |
| Scan My Outfit | Conditional | Improvement guidance | Conditional | Evaluation feedback |
| Today's Look | Relationship | Execution | Summary | Wear evidence |
| Wardrobe | Resource links | Feasibility | Conditional | Relevant evidence |
| My Looks | Primary | Actions | Conditional | Outcomes |
| Action Plans | Selection | Primary | Qualifying progress | Execution |
| Maintenance | Relevant look | Primary | Habit | Outcomes |
| Style Progress | History | Action evidence | Primary | Outcome evidence |
| Me preferences | Signals | — | Goal context | Learning evidence |
D05 defines exact requirements and paths.

## 16. Quality and acceptance
S16 identity/relationships/lifecycle/retrieval/feasibility; S17 guidance/readiness/completion/maintenance; S18 eligibility/calculation/goals/synchronization; S19 integrity/classification/context/provenance/correction; combined continuity/usefulness/outcome/learning. Five evaluation levels: component, system, combined, feature, lifecycle.

| ID | Scenario | Expected result |
|---|---|---|
| CO-T01 | Save external hair | No false ownership/suitability |
| CO-T02 | Generate without selection | Not selected |
| CO-T03 | Explicit selection | Correct relationship |
| CO-T04 | Save without trial | No fabricated trial |
| CO-T05 | Confirm wear | Qualifying execution evidence |
| CO-T06 | Remove garment | Revalidate current feasibility |
| CO-T07 | Historical outfit unavailable | Preserve valid wear history |
| CO-T08 | Insufficient barber knowledge | Grounded limitation |
| CO-T09 | Missing prerequisite | Blocked/conditional |
| CO-T10 | Partial action | Preserve partial |
| CO-T11 | Complete but dislike | Distinguish completion/dissatisfaction |
| CO-T12 | Duplicate completion | No duplicate effects |
| CO-T13 | No progress evidence | No invented progress |
| CO-T14 | Valid milestones | Accurate calculation |
| CO-T15 | Correct evidence | Recalculate affected measures |
| CO-T16 | Home and Me | Same authoritative progress |
| CO-T17 | Repeated classic saves | Contextual interest only |
| CO-T18 | Too formal for party | Situational interpretation |
| CO-T19 | Correct preference | Authoritative path |
| CO-T20 | Correct appearance | S03/M2 update/revalidate |
| CO-T21 | Mixed satisfaction | Separate dimensions |
| CO-T22 | Learning unavailable | No fabricated success |
| CO-T23 | Rights withdrawn | Prevent unauthorized display |
| CO-T24 | Account switch | Isolate information |
| CO-T25 | Change goal | Lifecycle/recalculation |
| CO-T26 | Feedback persistence fails | No false confirmation |
| CO-T27 | Recurring decision issue | Controlled improvement |
| CO-T28 | Unsupported knowledge feedback | Review, no automatic publication |
Expected scenarios only; no tests executed.

## 17. Architectural safeguards
| ID | Rule |
|---|---|
| CO-R01 | Stable traceable look identity |
| CO-R02 | Inspiration distinct from ownership |
| CO-R03 | Recommendation distinct from selection |
| CO-R04 | Selection distinct from execution |
| CO-R05 | Execution distinct from satisfaction |
| CO-R06 | Satisfaction not automatic general improvement |
| CO-R07 | Authorized valid saved references |
| CO-R08 | Authoritative current resource feasibility |
| CO-R09 | No silent rewrite of valid history |
| CO-R10 | Preserve actual objective in plans |
| CO-R11 | Eligible grounded practical knowledge |
| CO-R12 | Evaluate action prerequisites |
| CO-R13 | Qualifying completion evidence |
| CO-R14 | Contextual maintenance applicability |
| CO-R15 | No guaranteed professional outcome |
| CO-R16 | Approved evidence and calculation definitions |
| CO-R17 | App usage not automatic improvement |
| CO-R18 | No duplicate progress inflation |
| CO-R19 | Unknown distinct from zero |
| CO-R20 | Authoritative Home/Me progress |
| CO-R21 | Propagate progress corrections |
| CO-R22 | Preserve feedback source/subject/context |
| CO-R23 | Explicit distinct from inferred |
| CO-R24 | Situational not automatic persistent preference |
| CO-R25 | Correctable reversible learning |
| CO-R26 | No bypass of publication gates |
| CO-R27 | Controlled evaluated decision improvement |
| CO-R28 | Authorized private evidence utilization |
| CO-R29 | No false success |
| CO-R30 | Isolate independent failures |
| CO-R31 | Efficiency preserves correctness/evidence/quality |
| CO-R32 | Frozen approved UI/UX |

## 18. Product contribution and status
Understand, explore, decide, execute, maintain, improve and learn from actual experience. Four systems, 28 elaborated responsibilities, 64 dimensions, 12 combined layers, 24 contracts, 32 safeguards, 28 acceptance scenarios. 19/24 systems defined (79.2%); five of eight packages approved; 157 elaborated responsibilities across R1.1–R1.5. Counts are definition coverage, not implementation or production readiness. Original D03 registry reconciliation remains unverified. No actual implementation investigation, repository change or UI change. This Markdown consolidates the approved review rather than reproducing its interactive presentation verbatim.

Next: D03-R1.6 S20 Data & Persistence, S21 Integration & Providers, S22 Application Runtime. Then R1.7 S23–24 production foundation and R1.8 combined architecture.
