# FRA-03B — UI/UX Capability Mapping

12 December 2026 · Design evidence for review · Owned-wardrobe first slice

Use these classes to decide which capabilities a future blueprint can present as available. **A** mounted and verified at the stated layer, **B** mounted with incomplete verification, **C** internal and disconnected, **D** missing implementation, **E** governed, deferred or unauthorized. An A API or widget result does not establish a complete browser journey. [Controlled replay and provenance](../validation/FRA-03B_CONTROLLED_INTELLIGENCE_COMPARISON.md) · [Architecture baseline](FRA-03A_CUSTOMER_SOLUTION_AND_DECISION_CONTRACT.md)

## 1. Recommendation information and actions

| Element and customer need | Class and evidence | Producer, data, limits and future boundary |
|---|---|---|
| Recommended outfit, know what to wear | **A** mounted 200, **B** browser submission | `ComposeOutfits` / `GenerateOutfit`: typed components, selected request, scoped wardrobe. Retain existing DTOs. Internal results require an owner-bound outcome adapter and separate integration approval. |
| Owned garment, know which piece to use | **A** mounted, browser wardrobe read also verified | `WardrobeItemRepositorySQL`, canonical component ID, category and available attributes. Resolve media through existing authorized URLs. Ownership comes from server inventory. |
| Complete versus partial, know whether essentials are covered | **A** verified missing-bottom empty outcome; **E** new partial policy | A returned 204, B returned no feasible combination. Existing includes optional missing-piece annotations. Customer rules for presenting an essential-slot partial require explicit approved enforcement and mapping. |
| Occasion, know why the request matters | **A** mounted | Request field plus `OutfitOccasionExplanation` distinguish requested context and actual evidence. Travel can have no positive points even when another confirmed preference contributed. |
| Suitability evidence, judge the claim | **A** legacy rule support, **C** per-dimension evidence, **E** FFO influence | A's actual contribution is available. B's supported/unknown/ambiguous states need a reason-aware adapter and eligible claim authority. Arm C supplied no evidence for customer use. |
| Personalization reasons, know what affected selection | **A** bounded existing rule attribution, **C** richer trace | `_occasion_explanation` and current preference inputs. Broader ContextBuilder trace requires consumer mapping, data minimization and separate approval. Explicit clear remains authoritative. |
| Compatibility, compare supported choices | **A** mounted units and focused Flutter tests | `OutfitScoreSemantics` plus existing normalized match field. Show compatibility out of 100 and signed factors under QC-02. Internal values use different semantics and have no customer projection. |
| Limitations, understand why guidance is narrow | **A** existing empty reason/evidence absence, **C** richer dimensions | Mounted DTO and 204 outcome. B identifies missing relationships and scope. Avoid treating an unsupported finding as negative. Future copy needs typed reason mapping. |
| Alternatives, retain choice | **A** Compose result choices | Mounted ten choices versus four internal assembled choices on the fixture. Different generation and ordering are noncomparable as quality. A future adapter needs alternative policy and stable IDs. |
| Missing garment guidance, recover from a gap | **B** mounted `missingPieces` and empty case, essential recovery unverified | Legacy optional suggestion remains labeled unowned. For an essential missing garment, existing mounted engine emits empty reason. Specific recovery workflow needs approval and browser evidence. |
| Swap, keep an outfit and change one piece | **A** mounted Candidates/Swap, **B** browser | `GetOutfitCandidates` / `SwapOutfitSlot` and existing sheet. Verify owner and re-evaluate existing rules. Internal substitutions are **C** and lack equivalent action contract. |
| Save, return later | **A** mounted save and fresh reopen, **B** browser write | `SaveOutfit` / Saved Looks repositories, canonical owner IDs and immutable historical DTO metadata. Keep save explicit and retain the historical trust boundary. |
| Owned-only temporary budget | **C** internal finding, **D** mounted Builder input, **E** customer activation | No purchase required for a known owned-only set is distinct from a cost estimate. Existing Discovery cap is separate. No Builder budget or generalized affordability promise without approved scope, input and verification. |

## 2. Customer interaction states

| State | Class | Current evidence and future UX boundary |
|---|---|---|
| Sufficient information | **A** | Mounted Compose derives from valid typed occasion/mood/fit/palette and owned inventory. Existing results can expose the selected outfit and alternatives. |
| Incomplete information | **A** minimum-input behavior, **C** structured detail | Missing material or profile still permits recommendations on remaining evidence. Use existing limitations where evidenced. Internal uncertainty projection would require mapping and approval. |
| Conflicting preferences | **C** evidence dispositions, **E** precedence changes | Travel/Office differs without establishing customer conflict. Casual ambiguity is a separate token-resolution issue. Map conflict reasons explicitly before any customer notice. |
| Missing wardrobe pieces | **A** empty response behavior, **B** browser recovery | Missing bottom returns 204. Explain missing slot only when evidence supports it. Adding inventory uses existing Wardrobe. |
| Unsupported request | **A** typed invalid input handling, **D** generalized intent recovery | Existing request enums and validation remain authoritative. Internal contextual statuses do not establish a clarification workflow. |
| No eligible candidate | **A** existing empty and ownership checks, **C** granular internal reason | Distinguish empty inventory, missing essentials and a later governed evidence hold. Do not show placeholder purchases as results. |
| Clarification required | **D** general Builder workflow, **E** new enforcement | Existing form asks for selections. No tested question generator or clarification loop for internal ambiguous labels. Requires reason mapping, scope and UX review. |
| Limited recommendation | **A** current usable-with-missing-fields behavior, **C** internal disposition artifact | Keep recommendations grounded in available signals. Need display mapping for which parts are uncertain. |
| Service unavailable | **B** mounted errors and Flutter fallback, no new live probe | Preserve honest retry/error states and deterministic operation when optional model is unavailable. No fabricated result. |
| Historical saved result | **A** mounted fresh reopen, **B** browser create-and-reopen chain | Show saved compatibility and attribution from versioned metadata. Keep historical content distinct from current inventory and trust. |

## 3. Integration and design priorities

The strongest design evidence is the mounted owner-scoped closed loop. Use it to draft a result hierarchy of outfit and owned pieces first, actual reasons and uncertainty second, then alternatives and existing Swap/Save actions. Keep temporary context and confirmed preferences visually distinct. Place missing essentials and a useful next step in the empty state. An internal finding may inform a wireframe annotation but needs a typed mapping, a supported reason category, an agreed fallback and authorization before it can power production text.

Backend owns authentication, ownership, operational amounts, user authority, claim eligibility and score computation. Flutter owns presentation, accessibility and explicit action entry points. An adapter is missing for internal outcomes and evidence into Flutter-compatible DTOs, including a safe translation of Casual ambiguity. There is no internal substitute for mounted Candidates, Swap or Save. Arm C's blocked state rules out any proven improvement from FFO evidence. [Architecture seams](FRA-03A_CUSTOMER_SOLUTION_AND_DECISION_CONTRACT.md)

## 4. Five-tab implications

| Tab | Retain and improve from verified evidence | Future boundary and information to collect |
|---|---|---|
| Home | Retain existing Today and resume paths. Use honest owner-context and empty-state wording. | Internal look-feed decisions have no approved connection. Ask for occasion only where a choice needs it. |
| Discovery | Retain For You, observed source prices, catalog/owned separation and existing Budget Discovery scopes. | Budget browser submission remains open. Keep missing prices and mixed currency explicit. No inference that the owned Builder shares a catalog subtotal or offer stream. |
| AI Stylist | Retain existing typed tools and ability to hand off user intent. | Clarification and phrasing can support existing workflows when authorized. Avoid unverified live model or personalized suitability promises. Confirm only task-relevant intent. |
| Wardrobe | Retain owner inventory, canonical identity, item edit and entry into supported outfit flows. | Only ask for missing item details when they matter to the customer's decision. No invented fit or material data. |
| Profile | Retain confirmed preferences, manual choices, explicit clears and Saved Looks. | Never treat a temporary outfit choice as an edit or a historical score as current evidence. Appearance collection stays optional and independent of the owned slice. |

## 5. Blueprint readiness and prohibited promises

**Conditionally ready for a separately authorized customer experience blueprint and wireframe phase.** Design with A outcomes and explicit B validation labels. Use C/D/E states only as annotated dependencies or deferred options. Browser submission and save, budget submission and appearance submission are still verification gaps. The comparison resolved fixed IDs for this internal replay. No layout, navigation or runtime route was changed.

The UI must not promise FFO-validated suitability, calibrated confidence, commercial affordability in owned Builder, automatic hard-constraint enforcement, universal attribute interpretation, guaranteed exact equivalence between scorers, or a live shared decision workflow. A human review of outfit wearability and explanation usefulness, resolution of the Casual terminology seam and later authorization for any customer adapter remain prerequisites.
