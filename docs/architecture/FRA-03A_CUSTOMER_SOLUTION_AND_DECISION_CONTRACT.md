# FRA-03A — Customer Solution and Combined Intelligence Architecture

12 December 2026 · Architecture proposal for review · Working-tree baseline on `main`, HEAD `ddb3f50`

## 1. Executive summary

A customer should be able to turn an occasion and their actual wardrobe into an outfit they can wear, understand, adjust and retrieve later. **Keep Wardrobe → Outfit Builder → Recommendation → Saved Looks as the first slice.** It has an owner-scoped inventory, an established Compose/Generate/Swap pipeline, transparent scoring and explanations, and positive mounted save/reopen evidence. Browser submission remains unverified. Discovery would introduce purchased inventory and offer freshness before the core outfit decision is proven. Hairstyle/grooming would introduce model availability and uncalibrated photo evidence. AI Stylist would add open-ended intent and model orchestration. Each can consume the same concepts later.

The existing customer path remains authoritative. Module 2 contributes relevant, authorized personal evidence. Module 3 contributes eligible knowledge, with operational vocabulary and legacy rule evidence identified separately. Module 4 provides existing internal evaluation and composition contracts for a future controlled comparison. One application boundary would bind the owner, request and inventory, then project either path into a typed outcome. This is a proposed mapping, with no new scorer, route, data store, gate activation, or customer integration.

[FRA-01 baseline](../validation/FRA-01_FUNCTIONAL_REALITY_AUDIT.md) · [FRA-02A guarded PostgreSQL](../validation/FRA-02A_POSTGRESQL_VERIFICATION.md) · [FRA-02B mounted journey](../validation/FRA-02B_CUSTOMER_JOURNEY_BASELINE.md) · [Consolidated verification](../validation/FRA-02C_6_CONSOLIDATED_QUALITY_VERIFICATION.md)

## 2. Customer solution definition

**Customer intent.** “Help me decide what to wear from what I own, for this occasion.” Show one workable outfit where possible, useful alternatives, why the selected pieces work, and any gaps the customer can address. Let the customer change the temporary request, swap a piece, or save the outfit explicitly. Persist the saved item references and historical explanation with owner identity. Keep temporary inputs local to the decision.

| Scenario | Required inputs | Expected outcome and acceptance evidence |
|---|---|---|
| Office, owned pieces | Office request, owner inventory, available category/attributes and evidenced formality rule | Show a legally composed outfit or explain the constraint. Attribute Office support only to a rule that actually contributed. Clearly label owned items. |
| Travel, owned pieces | Travel request, wardrobe and any confirmed practical requirement applicable to this task | Travel appears as the requested context. The customer sees why the actual selection scored, or that Travel-specific support is unavailable. No inferred weather or itinerary. |
| Occasion conflicts with saved preference | Temporary occasion, current owner preference and resolved evidence | Show both inputs in their proper roles. Preserve existing union scoring during the comparison. A disagreement requires actual evidence. Offer a choice if a binding priority needs clarification. |
| Missing essential garment | Canonical slot coverage, eligible inventory and explicit constraints | Show an honest partial outcome if allowed by policy, or explain the missing slot and offer to add a garment/change the request. An unowned suggestion remains informational. |
| Incomplete garment attributes | Owner ID, category and known attributes, with absent fields retained explicitly | Preserve otherwise eligible garments. Avoid claiming color, material or fit support on missing evidence. Ask for an attribute only if it would change a material decision. |
| Temporary budget | Amount, ISO currency, and item vs outfit-purchase scope | First slice uses owned pieces, with no new purchase required when complete. Budget is retained as temporary context and does not become a price claim or saved preference. A future shop-assisted option needs current comparable prices and a separately approved policy. |
| Incomplete personal information | Owner inventory and request; personal data optional | Offer useful limited guidance on available evidence. No requirement to submit appearance information. Ask a focused clarification only when necessary. |
| Explicitly cleared preference | Current resolved profile and clear disposition | The cleared value cannot contribute through current inference or history. Explain using remaining evidence. No forced re-entry of the cleared value. |

**Success criteria.** Every recommendation references the actual owner inventory. A required or unresolved constraint is visible. Every assertion identifies actual evidence, and unknown information can stay unknown. Swap preserves unchanged pieces where the current contract requires it. Save and fresh-session reopen agreed historical details without making them new facts. Evaluations should also observe whether customers can identify a wearable choice, understand the main reason, and recover when a garment or detail is missing. Those customer outcomes need subsequent browser and product verification.

Quality acceptance follows the [policy review](../validation/FRA-02C_QUALITY_CONTRACT_REVIEW.md) and verified corrections for [explanation](../validation/FRA-02C_2_EXPLANATION_INTEGRITY_IMPLEMENTATION.md), [score presentation](../validation/FRA-02C_3_SCORE_REPRESENTATION_IMPLEMENTATION.md), [currency](../validation/FRA-02C_4_CURRENCY_AFFORDABILITY_IMPLEMENTATION.md), and [appearance evidence](../validation/FRA-02C_5_APPEARANCE_EVIDENCE_IMPLEMENTATION.md).

## 3. Current functional architecture

Paths in the following table are relative to the repo. Flutter code lives under `newproject/flutter_application_1/lib`.

| Customer action | Mounted path and actual implementation |
|---|---|
| Retrieve/edit profile | `features/profile/data/user_profile_client.dart` and `user_profile_repository.dart` → `GET/PATCH /v1/users/me` in `backend/app/api/routers/users.py::get_me, update_me` → `application/users.py::UpdatePreferences` and `UserStateRepositorySQL`. Confirm/correct/clear has an explicit attribute-actions route. |
| Retrieve wardrobe | `features/wardrobe/data/wardrobe_client.dart` → `GET /v1/wardrobe/items`, `api/routers/wardrobe.py::list_wardrobe_items` → `WardrobeItemRepositorySQL`; object URLs resolved through authorized storage. Builder loads wardrobe through its backend, independently of Flutter's visible list. |
| Submit Builder | `build_outfit_screen.dart` → `outfit_generation_screen.dart` → `OutfitRepository` / `OutfitClient.composeOutfits` → `POST /v1/outfits/compose`, `api/routers/outfits.py::compose_outfits` → `application/outfits.py::ComposeOutfits`. Request includes occasion, mood, fit, palette, optional query/weather text, preferred IDs, limit and seed. |
| Generate one | `OutfitClient.generateOutfit` → `POST /v1/outfits/generate`, `generate_outfit` → `GenerateOutfit` / `_derive_outfit`. Flutter has a single-generation fallback path. `/generate-multi` is a hidden compatibility route for Compose. Preserve these differences when comparing behavior. |
| Candidate construction and selection | `application/outfits.py::_load_owner_wardrobe, _preferred_occasions`; `domain/services/analysis_rules.py::generate_outfit_candidates, score_outfit_candidate, rank_outfit_candidates`. Application maps through `_occasion_explanation` and recommendation DTOs. Existing stable order uses score, component count and canonical IDs. Optional seed selection is an existing contract. Flutter result screens render DTO candidates and allow choice without re-ranking them. |
| Choose swap | `presentation/widgets/outfit_slot_swap_sheet.dart` → `OutfitClient.getCandidates, swapSlot` → `POST /v1/outfits/candidates` and `/swap-slot` → `GetOutfitCandidates` and `SwapOutfitSlot`. Owner/category validation, compatibility recomputation and evidence are server-side. |
| Save and reopen | `outfit_recommendation_screen.dart` → `OutfitClient.saveOutfit` → `POST /v1/outfits/saved`, `api/routers/outfits.py::save_outfit` → `SaveOutfit` / `SavedLookRepositorySQL`. `GET /v1/looks/saved` and `GET /v1/looks/saved/{saved_look_id}` in `api/routers/looks.py::list_saved_looks, get_saved_look` scope/hydrate the saved row. `features/profile/presentation/saved_looks_screen.dart` and `saved_look_details_screen.dart` render it. |

Drive the mounted path through these existing routes when checking compatibility. Profile and wardrobe reads and Discover pricing were exercised in Brave. Generate, Compose, candidates, Swap and save/reopen are connected and verified in the guarded mounted API, with the browser write path still open. QC-01/02 wire records include `occasionExplanation` and `scoreSemantics`. Repository checks protect canonical ownership. Saved explanations, legacy prose and scores remain historical display data. Outfit knowledge scoring in the mounted path is legacy deterministic behavior, including a temporary/persistent occasion union and a single five-point common-code contribution. It does not call the shared Module 4 session or make published FFO claims. Discovery Complete Looks, mounted Builder and internal recommendations can all construct outfits but have distinct contracts. Their similitude is a reason to compare adapters, not to consolidate engines in FRA-03A.

```mermaid
flowchart LR
  P["Flutter Profile and Wardrobe"] --> U["Owner Profile and Inventory APIs"]
  B["Flutter Builder and Swap"] --> A["Mounted Generate / Compose / Candidates / Swap"]
  U --> SQL["PostgreSQL UserState, WardrobeItems, SavedLooks"]
  A --> SQL
  A --> R["Existing analysis_rules ranking"]
  R --> D["Recommendation DTO and QC evidence"]
  D --> B
  B --> S["SaveOutfit and owner-scoped retrieval"]
  S --> SQL
  I["Internal SharedDecisionSession"] -. "isolated evaluation only" .-> Q["Internal consumers"]
```

## 4. Proposed combined architecture

```mermaid
flowchart LR
  C["Customer intent and constraints"] --> F["Existing Flutter inputs and result surfaces"]
  F --> B["Proposed server-side request and response mapping"]
  B --> O["Existing auth, wardrobe, media and saved operations"]
  O --> B
  M2["Module 2 resolved personal evidence"] --> B
  M3["Module 3 purpose-eligible knowledge or explicit absence"] --> B
  B --> L["Existing mounted legacy decision path"]
  B -. "authorized offline comparison only" .-> M4["Existing Module 4 shared session and evaluations"]
  L --> D["Typed decision outcome and evidence"]
  M4 -. "comparison projection" .-> D
  D --> F
  F --> S["Explicit save as historical snapshot"]
```

The proposed boundary adapts typed existing contracts. Operational records remain authoritative at source, user authority stays in the User Model, and claims carry eligibility and provenance. The first proposed customer slice remains owned-wardrobe only. Comparison is a separate runner with no production route or mode switch.

## 5. Module 2 responsibility and attribute map

Use the existing seven-subject maturity model. Relevant sources are `docs/validation/MODULE2_USER_MODEL_FINAL_CLOSURE.md`, `docs/backend/DECISION_ENGINE_ARCHITECTURE.md`, `backend/app/domain/services/{context_builder,decision_context}.py`, and DEC-043. Table entries distinguish mounted Builder, other consumers and proposed comparison use.

| Existing subject / inputs | Collection, authoritative storage, current use | First-slice boundary |
|---|---|---|
| Understanding the person | Auth/session resolves owner; `users` and `user_state.style_profile` hold profile baseline. Manual appearance editors and typed run observations contribute provenance; facial details live in `facial_profile`, media/run evidence separately. Hairstyle/grooming have separate reuse gates. | Identity scope required. Appearance, body and hair optional and excluded from first-slice scoring unless separately authorized. No requirement for photos or measurements. |
| Goals & desired change | Legacy `appearanceGoals` note and E4/G4 `structuredGoals`, desired changes, preserve characteristics and trade-offs through profile editing; UserState. Stylist contextual use exists; Builder receives temporary intent directly. | Use only supported request intent and explicit priority. Stored goals can be described as context in an isolated comparison if declared, without automatic enforcement or persistence expansion. |
| Preferences and style identity | Profile edits store `preferredOccasions` and E5A/G4 aesthetics, colors, materials, patterns, categories, styles, sizes and fit groups. Discovery/Stylist consume subsets. Builder reads saved occasions and temporary fit/palette/mood, with existing selected/saved signals. | Relevant confirmed occasions and temporary selections are enough. Preserve current union and legacy influence. Negative preferences, hard exclusions, preference aliases and per-category fit application require explicit coverage and policy. |
| Lifestyle, context and constraints | E6A lifestyle and E6B practical accommodations are owner state. Events and optional weather are operational. Budget amount and code are preference context where stored; Discovery cap belongs to a request. | Occasion required as a typed request or explicit supported default. Consider verified wardrobe availability. No inferred dress code/weather from name, date or location. No budget precedence transfer from Discovery. Comfort, maintenance and time remain context unless approved. |
| Evidence, confidence and uncertainty | `attributeEvidence`, authoritative profile projection, source-run and evidence metadata. Manual confirmed/corrected values, observations and inference are separate. | Carry source, status, applicable value, freshness and clear markers. Exclude unassessable, unconsented or irrelevant fields. No promotion of inference or heuristic confidence. |
| History, corrections and updates | Current UserState, append-only history foundation, `analysis_runs`, and historical saved records. Explicit user actions can confirm/correct/clear. History activation remains governed. | Resolve current owner data and tombstones before evaluation. Historical reads can explain history but cannot restore a cleared value. No change to activation, retention or collection. |
| Behavioral learning and evolution | Feedback, saved looks, wear events and Discovery signals, with learning controls and explicit suggestion acceptance under DEC-043 POL-20. Existing scorer consumes bounded signals under its own gates. | Preserve current legacy use. Freeze inputs or declare empty in the controlled pair. No silent guest transfer or automatic suggestion promotion. |

## 6. Module 3 coverage and eligibility

A disk-only read of `app.data.ffo.corpus.load_documents` returned **489** documents (66 published, 9 reviewed, 414 draft) with digest `6836d8e7ac7ea78615930631030bc3f533e770b1a2afcc81993f45ec21fc9b98`. Counts below are document counts by `entity_kind` (published/draft), not admissible claim totals. The [Module 3 closure](../validation/MODULE3_FASHION_KNOWLEDGE_FINAL_CLOSURE.md) and [knowledge architecture](../backend/KNOWLEDGE_ARCHITECTURE.md) describe the hybrid ownership and purpose gates. DEC-031/032/033/034/036 govern operational identity, publication, unknown confidence, qualitative rules and offline fixture admission.

| Need | Local evidence coverage and example | Allowed influence |
|---|---|---|
| Garment identity/category | 9/18, `alias-trench` published, `rule-garment-identity-and-taxonomy` draft. SQL wardrobe category and garment identity are independently authoritative operational fields. | Canonical terms can be resolved for eligible purposes. Aliases confer no fit or compatibility claim. Draft only under isolated inspection authority. K10 dormant. |
| Outfit assembly/compatibility | 0/14, `rule-k11-complete-appearance` draft. Mounted slot and score behavior uses legacy code. | Baseline legacy evidence or separately authorized fixture claims in comparison. K11 dormant. |
| Color relations | 7/43, `term-beige` published, `rel-color-beige-alternative-cream` draft. Legacy palette mappings already operate. | Published identity is distinct from a relationship or ranking rule. K9 dormant. |
| Fit and silhouette | Fit 3/8, silhouette 5/9. `term-regular-fit` and `term-oversized-silhouette` published. `rule-silhouette-and-proportion` draft. | Known label may be usable. Physical fit, size conversion and body-based suitability need support and authority. |
| Occasion/formality | 0/31, `rule-k13-dress-code-intelligence` draft. Legacy operational occasion codes and `analysis_rules` still apply. | No inference that Office or Travel automatically matches. K13 dormant. |
| Material/season | Material 6/5, textile 6/7, climate 0/7. Cotton and denim terms published. `rule-k13-weather-climate-seasonal` draft. | Material identity is not climate or comfort evidence. Known inventory is operational; weather requires authoritative fresh context. |
| Aesthetic | 8/28, `term-classic` published and `rule-k12-aesthetic-blending-contrast` draft. | User preference and a known aesthetic label may remain distinct from an eligible aesthetic rule. K12 dormant. |

`corpus.is_customer_evidence`, `is_rankable` and `domain/services/knowledge_resolver.py::_evaluate_doc_eligibility` apply lifecycle, purpose, claims, review/evidence requirements, and relevant trusted authorization, snapshot identity and gate checks. Registry and authority inputs are trusted server-side only. A published term, a reviewed document or qualified internal inspection cannot authorize claim consumption alone. Unknown draft provenance confidence stays unknown. Synthetic fixture grants are scoped and confer no customer eligibility. Keep FFO claims, legacy hardcoded rules, operational products and model-generated prose distinct in all traces. This audit sampled record classes and inspected the gates. It did not issue any eligibility receipts or admission decisions.

## 7. Module 4 capability mapping

[Frozen decision architecture](../backend/DECISION_ENGINE_ARCHITECTURE.md) · [D1 shared architecture](../validation/module4/d1/d1_5/D1_5_FINAL_SHARED_ARCHITECTURE.md) · [D1.4C outfit consumer](../validation/module4/d1/d1_4c/D1_4C_OUTFIT_CONSUMER_INTEGRATION_CONTRACT.md) · [D2 combined appearance architecture](../validation/module4/d2/d2_7/D2_7_COMBINED_APPEARANCE_HARMONY_ARCHITECTURE.md)

| Capability | Current implementation and gap |
|---|---|
| Compose context | `application/decision_composition.py::build_shared_decision_session` calls `domain/services/context_builder.py::ContextBuilder.build` once, holds immutable resolved context, and defaults its operational source to `CatalogKnowledgeSource`. `SharedDecisionSession.for_task_request` strips old request traces and re-resolves the temporary input. Needs an owner-scoped Builder input mapper. |
| Evaluate outfit and evidence | `SharedDecisionSession.evaluate_outfit`, `evaluate_outfit_with_provenance`, and `application/outfit_consumer.py::evaluate_outfit_internal` support internal evaluation. `application/contextual_evaluation.py` supplies per-dimension dispositions. `KnowledgeResolver` binds eligible evidence by purpose. An unsupported or unknown finding stays separate from conflict and eligibility to rank. Exact path, snapshot and policy inputs must be pinned in comparison. |
| Sequence outfit recommendations | `application/recommendation_intelligence.py::recommend_outfits_internal` checks owner, retrieves candidate data and uses existing Complete Looks assembler. It may include catalog candidates. `_assess` yields internal rankability/holds. Ranked entries preserve assembler order with additional budget feasibility checks when applicable. It is not a drop-in replacement for mounted Builder Compose. Supply a verified empty catalog adapter or equivalent controlled owned-only boundary in FRA-03B. |
| Other consumer boundaries | Internal hairstyle, grooming, product, look feed and Complete Looks methods exist on the session. D2–D11 work provides progressively richer evaluation inputs, constraints, provenance and explanations, with release policies unresolved. The consolidated working-tree record keeps D12 paused. Existence of internal consumers provides no authority for customer rollout. |
| Missing Builder parity | Mounted limit, seed selection, complete error meanings, owner slot candidate filtering, controlled substitution and recomputation, save idempotency, refresh/reopen and Flutter DTO projection do not come together in a shared-session operation. Keep existing mounted implementations. Map equivalent fields first. Mark unsupported or noncomparable operations explicitly and defer adapter implementation. |
| Persistence | Internal session is an in-memory task boundary. Existing app services own wardrobe reads, Saved Looks writes and history. Do not persist internal traces, scores or knowledge references to customer records until specified and authorized. |

**D1–D12 lineage.** D1 defines identity, personal context, knowledge resolution, and cross-feature composition. D2 handles appearance as evidence and applicability dimensions. D3 fashion, D4 personalization, D5 contextual constraints, D6 recommendation and D7 explanation map to the inspected `backend/app/application/{fashion_evaluation,personalization_evaluation,contextual_evaluation,recommendation_intelligence,explanation_intelligence}.py` consumers. D8 exercises shared decision quality via `backend/tests/test_shared_decision_quality.py`. The consolidated baseline records D9–D11 as internal integration and verification, including guarded D10/D11 persistence and knowledge eligibility checks. D12 remains paused. These are maturity boundaries, not a customer launch sequence. [D1–D8 roadmap](../validation/module4/d0/D0_D1_TO_D8_IMPLEMENTATION_ROADMAP.md) · [D10/D11 baseline](../validation/FRA-02A_POSTGRESQL_VERIFICATION.md)

## 8. Operational services

Authentication and session handling establish the owner server-side; repository scope validates canonical garment IDs on selection, swap and save. Wardrobe is authoritative inventory and source for measured/declared item attributes. Postgres persists inventory, owner state and saved snapshots. Media and signed URLs remain with upload, validation and storage services. Catalog, retailer offers, stock and time-stamped observed amounts are commercial facts. A request cap carries amount/currency and scope. Unknown price or currency is explicitly unknown, owned items have no acquisition price, only complete comparable purchase lines support a subtotal, and mixed currency remains excluded under QC-03. No catalog facts enter FFO. Events/weather context must name source, freshness and explicit request relevance. Existing weather adapter and contextual freshness contracts do not establish a live provider in this slice. Save/reload uses current owner rights and historical content rules.

## 9. Ollama responsibilities

Inspect `backend/app/ai/{intent,llm_backend,vision_appearance_adapter,mediapipe_face_adapter}.py`, `application/outfits.py::_safe_styling_rationale`, and [AI integration architecture](../backend/AI_INTEGRATION_ARCHITECTURE.md). Existing natural-language parsing can propose bounded typed intent; explicit selected inputs and validated codes remain authoritative. Vision extracts narrowly supported observations subject to consent, validation and QC-04. AI may phrase explanations, limitations, alternatives or a targeted clarifying question from supplied facts. QC-01's optional hook selects existing styling wording and cannot inject claims. Typed validation and deterministic auth, eligibility, constraints, pricing, ranking, provenance and authority remain server-owned. A model timeout or unknown response produces a supported deterministic or limited outcome. Prior local model inventory and synthetic inference do not establish deployed availability or accuracy. FRA-03A ran no model inference.

## 10. Proposed typed customer solution contract

Conceptual types reuse existing DTOs and domain concepts. Additions describe the adapter boundary, not a new wire route.

| Layer | Existing to reuse | Proposed projection or addition |
|---|---|---|
| Request | `OutfitCompositionRequest`, `OutfitGenerateRequest`, `OutfitCandidatesRequest`, `OutfitSlotSwapRequest`; internal `RequestContext` | A server-bound request envelope with typed action, validated temporary inputs, intent provenance and explicit inventory policy. Budget, dress code and elapsed styling time unsupported by mounted Builder unless policy and API additions are later approved. |
| Personal understanding | `DecisionContext`, `EvidenceSnapshot`, `AttributeEvidenceSnapshot`, context resolution trace | Project each relevant field as confirmed, observed/inferred, explicitly cleared or unknown, with source, timestamp and eligible purpose. Owner scope supplied server-side. |
| Operations | `WardrobeItemRecord`, canonical slot/category, product and offer records | Explicit inventory completeness, availability and fact source. For first slice, only owned garment IDs are eligible. Future purchase evidence is optional and separately typed as amount/currency/freshness/complete. |
| Knowledge | `KnowledgeQuery`, `KnowledgeResolutionResult`, `CombinedDecisionInput`, `EligibilityOutcome` | Snapshot digest/time and purpose, claim/record versions, authorization state, missing and excluded evidence. An explicit empty knowledge source is a valid outcome. |
| Decision | Existing `OutfitCompositionResponse`, `OutfitCandidateResponse`, `OutfitOccasionExplanation`, `OutfitScoreSemantics`; internal evaluation records | Proposed disposition, eligible and selected candidate refs, alternatives, scoped per-constraint finding, actual contributors and limits. Preserve separate rank units; never coerce internal statuses or ranks into legacy percentage. Include clarification/abstention only when supported. |
| Presentation | Existing Builder, option rows, result, swap sheet and saved detail | Render pieces, evidenced why, uncertainty, alternatives and next action. Missing piece is clearly unowned. Selection and presentation are not authority to re-score. |
| Persistence | `SaveOutfit` and `SavedLookRepositorySQL`, current owner-bound hydration | Preserve canonical refs and contract/version provenance. Separate trusted server-origin decision facts from printable client historical content. Any trust-upgrade or new stored authority needs an explicit proposal and approval. |

## 11. Information precedence and unresolved policies

- **Existing rules to preserve.** Current confirmation/correction beats conflicting inferred appearance information under Module 2 authority controls. Explicit clear blocks resurrection from past evidence. Owner scope and canonical inventory are eligibility preconditions. Legacy Builder combines temporary and saved occasion codes as implemented, without making a new general precedence rule. A zero occasion contribution is not conflict evidence. Current verified operational fact constrains how a knowledge rule can be applied. Published identity does not override ineligible claims. Historical saves are display records.
- **Suggested guardrails for comparison and later design.** Mark hard constraints explicitly and evaluate them before preference ranking. Record supported incompatibility separately from unknown and unresolved applicable requirements. A temporary request is ephemeral. A user can resolve a conflict explicitly. No silent learning or persistence from the decision.
- **Open policy.** POL-09/18 affordability and context precedence, POL-13/14 size/fit inference, POL-15 goals, POL-17 comfort/dress/maintenance time and POL-19 negative-group enforcement remain bounded/deferred. Decide later whether temporary occasion changes can override saved preferences, when a partial outfit is acceptable, which constraints block presentation, and when to ask versus abstain. DEC-043 and DEC-044–047 remain the current boundaries.

## 12. Five-tab responsibility map

| Tab | Customer purpose and inputs | Reuse, outcome and boundary |
|---|---|---|
| Home | See usable daily ideas and resume existing journeys, with current owner context and approved event context | Existing Today/Looks and wardrobe insights. Show a timely entry point. No separate durable preference editor or ranking implementation. |
| Discovery | Browse, find and compare products or inspiration, enter temporary scope and budget | Existing For You, Complete Looks, trending, retailer offers, events. Present prices and gaps per QC-03. Catalog and budget variants are separate from owned Builder. Browser budget submission and real catalogue operations remain open. |
| AI Stylist | Express unstructured goals, ask questions, act on grounded options | Existing assistant/reasoning clients and contextual tools. Delegate journeys rather than creating a competing evidence authority. Model availability and live verification remain separate. |
| Wardrobe | Maintain actual owned garments and choose inputs for outfit planning | Existing CRUD, images and owner availability; launch or hand off to existing Builder where supported. Shares item identity, not new preference state. |
| Profile | Manage confirmed personal facts and preferences, retrieve saved decisions | Current profile routes, appearance review/manual edit and Saved Looks. Separates data being confirmed now from historical recommendations and temporary Builder inputs. |

Relevant baseline navigation and architecture are in [screen map](../SCREEN_MAP.md), [product blueprint](../PRODUCT_BLUEPRINT.md) and [project architecture](../ARCHITECTURE.md).

## 13. First vertical-slice integration design

1. Keep current Builder default and route contracts. Capture matched owner inventory and minimal declared request data in the future isolated harness. Validate authentication, candidate identity, data-availability flags and requested action before evaluation.
2. Generate the existing legacy baseline through mounted Compose / Generate. Evaluate ownership, rule contributions, filters and score units with existing regression evidence. Keep Candidates, Swap and Save operationally authoritative there.
3. In a separately authorized comparison runner, project the same inputs into Module 2 resolution and Module 4 shared context, with purpose-bound knowledge or explicit absence. Feed only owned garment candidates. Record dimension/evidence findings and unresolved requirements. If enum semantics differ, retain original fields and mark unmapped dimensions.
4. Compare candidate and evidence facts before considering any UI or route changes. Future customer projection requires explicit approval, positive browser proofs and interface compatibility. Keep existing fallback behavior and historical reopen.

## 14. Existing versus proposed interface mapping

| Integration seam | Existing | Proposed / actual missing |
|---|---|---|
| Flutter → Builder | Existing request/form, canonical IDs, Generate/Compose/Swap/Save DTOs | No first-release route needed for architecture or comparison. Future typed outcome adapter and supported state mapping are missing. |
| User Model → shared evaluation | `ContextBuilder` resolution and owner scopes | Minimal approved Builder projection, profile version/clear provenance trace and comparable input fixture. |
| Wardrobe → both engines | Existing owner repository and internal scoped inventory inputs | One fixed-ID, immutable input case with identical category/attribute null handling. Internal retrieval must be unable to introduce catalog items for this comparison. |
| FFO → shared engine | Corpus and resolver gates, purpose-bound authorization types | Exact snapshot manifest and eligibility/receipt matrix. No implicit grants or new approvals. |
| Internal result → live Builder operations | Internal assessment, assembly and rankable outputs | No equivalent customer session adapter for Swap/Candidates/Save or exact legacy ranking units. Leave these on mounted services. |
| Recommendation → history | Existing SaveOutfit and Saved Looks hydration | Comparison trace artifact outside customer storage. Any new trusted-decision retention scheme is a later policy question. |

## 15. FRA-03B controlled comparison plan

**Design only.** A side is the existing customer engine through guarded mounted routes. B side is the existing internal shared Module 4 context and outfit evaluation, with owned wardrobe components and empty catalog retrieval. Record fixed synthetic owner and garment IDs, categories, timestamps, missing attributes, immutable provenance, explicit clear markers, flags, API commit/working-tree manifest, evaluation time, and identical request scenarios. Run Office, Travel, contradictory context, missing piece, incomplete attributes, temporary cap, limited profile and clear cases. Include a foreign-owner probe and repeat each with the same IDs and ordering. Where the mounted DTO lacks a temporary cap, record “not evaluated” for that arm and do not simulate parity by persisting a budget.

Pin the corpus digest, doc and claim IDs/revisions, schema/version and purpose, resolver version, gate state, evidence/review status and authorization source. Default comparison includes an explicit no-eligible-knowledge control. A separate fixture arm can consume only specifically authorized offline fixtures or independently authorized evidence. Label legacy rules, operational identity and fixture-only claims separately. Re-query before execution; refuse digest/grant mismatch. No promotion, gate activation or customer visibility.

| Comparison | Expected invariants | Improvement questions for later evaluation |
|---|---|---|
| Candidate and alternatives | Zero foreign or unowned items in owned-only candidates; stable results for identical inputs; missing/unsupported slots explicit. | Are suitable alternatives still offered without suggesting imaginary inventory? |
| Constraints and relevance | Known hard ineligibility is preserved; unknown is not marked passed or rejected without evidence; clear remains clear. | Does the internal path recover better with incomplete attributes or preference conflict? |
| Knowledge grounding and explanation | Every contribution traces to a real rule/provenance; unauthorized/draft evidence cannot contribute; requested occasion is not claimed as proven support; zero is not conflict. | Are explanations more useful and accurate when claims are eligible? |
| Uncertainty and abstention | Numeric units are reported per path, never compared as equivalent. Unknowns, insufficient evidence and absence of an eligible candidate have distinct dispositions. | Are clarification and limited guidance valuable without excessive aborts? |
| Owner and repeatability | Same owner inventory/version, stable IDs and time, exact captured input and output manifests. No write to customer data or release gates. | Which adapter fields are enough for the first slice? |

Use blinded human review for outfit wearability, occasion and formality judgment, acceptable alternatives, explanation usefulness and whether abstention helps. Human review cannot replace automated authority and provenance assertions. Evidence supports comparison hypotheses only; no claim of superiority is made here.

## 16. Remaining verification gaps

A = architecture definition; I = internal comparison; C = customer integration; R = production release.

| Open issue | A / I / C / R dependency | Later owner action |
|---|---|---|
| V06-01 browser Builder submission/Swap/save, Discovery budget, appearance submission | A no; I no for controlled API comparison; C yes for affected routes; R yes for affected journeys. | Separately authorize browser journey replay with stable controls and capture request/response/visible outcome. |
| V06-02 legacy Saved Looks occasion test | A no; I no if historical authority boundary is pinned; C scoped; R green release suite. | Approve legacy test alignment or explicitly decide context compatibility. |
| V06-03 legacy bare-currency assertion | A no; I no; C price presentation QA; R green suite. | Approve test-only alignment to QC-03. |
| V06-04 four invalid backend image fixtures | A no; I no for owned-only; C authority verification for appearance; R scope dependent. | Authorize test-only valid synthetic fixture replacement while preserving assertions. |
| V06-05 broader backend incomplete | A no; I focused guard required; C/R broader regression required for affected surfaces. | Timebox and diagnose broader suite with authorized local services. |
| V06-06 representative photo calibration and live Ollama | A no; I no for deterministic owned-only; C/R required for appearance-derived or live model-dependent claims. | Separate consented calibration and deployed-model verification, with no new default thresholds without approval. |
| V06-07 fixed synthetic IDs | A no; I yes; C/R useful deterministic regression input. | Authorize fixed-ID harness under disposable safeguards in FRA-03B. |

## 17. Security and governance boundaries

Authentication and owner scope come from FastAPI dependencies and SQL repositories. Internal candidate contexts use owner-scoped identifiers, evaluation-time and evidence purpose. K8–K14 provider defaults are inspected in `application/knowledge_gates.py::inspect_guidance_gate_dormancy` and reported dormant in FRA-02C.6. Customer routers do not call `build_shared_decision_session`; internal references live in decision composition and internal consumers. FFO gate activation, publication, fixture admissions, history activation and production exposure each need their own release authority. Raw medical or biometric conclusions, paid provider requests, cross-account lookups and new history collection are outside this slice. No model, client-supplied snapshot, route input or unauthorized claim can grant itself provenance or eligibility.

## 18. Implementation dependencies

Before any later implementation: approve the product and precedence decisions below; establish fixed IDs and a protected synthetic baseline; pin exact contract/version and snapshot manifests; verify owner scopes and no leakage; document effective context with no eligibility promotion; compare behavior before choosing a mapping; and obtain separate approval for any runtime adapter, browser release, persistent trace or production gate. Keep current Flutter, FastAPI and PostgreSQL ownership boundaries. WP-U7 history lifecycle and production activation, Module 3 review/consent/calibration, and Module 4 D12 remain open or gated as recorded in CURRENT_STATE. Working-tree changes in image/appearance extraction, shared/profile evidence, QC presentation and tests predate this architecture report and were preserved.

## 19. Required product-owner decisions

1. Confirm the owned-only first slice, the minimum wearable slot set, and whether to show a partial outfit or abstain for a missing essential item.
2. Decide when a temporary occasion can override persistent preferences in any future path. Keep the existing union behavior until explicitly changed.
3. Define whether stored exclusions, comfort, climate and dress-code evidence are advisory or hard constraints, and when missing evidence warrants a clarification.
4. Approve the budget scope for any later shop-assisted slice, including treatment of fees, unknown or stale offers and no FX. Keep QC-03's current INR behavior.
5. Decide what top outcome/alternative and evidence limitations merit customer display, and what server-generated historical evidence may be retained. Keep current client snapshots non-authoritative.
6. Approve the separate comparison scope and grants, then decide human review and release thresholds after results. None of these decisions is recorded as accepted here.

## 20. FRA-03B readiness recommendation

**Conditionally ready for authorization review.** The mounted customer path, internal shared Module 4 interfaces and isolated database guard are available. Require approval of the owned-only comparison, fixed inventory IDs, exact source/knowledge snapshots and permissions, invariants and a no-customer-wiring runner. Lack of production FFO authorization, representative appearance validation, and incomplete browser coverage are release limitations. They do not prevent a separately sanctioned deterministic, internal comparison that excludes those unverified inputs.

This deliverable was verified by source inspection, read-only corpus enumeration and cross-checking the existing mounted and browser evidence. No runtime comparison, new tests, inference, migrations, knowledge changes, customer wiring or approval-state edits were performed. Skill used: audit-verify-explain-grade-5.
