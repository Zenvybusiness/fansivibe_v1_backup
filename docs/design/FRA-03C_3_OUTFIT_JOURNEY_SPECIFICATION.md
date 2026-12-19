# FRA-03C.3 — Owned outfit journey specification

## Goal, boundary and evidence

A customer with owned pieces can choose an outfit for the current context, understand why it was suggested, change a piece and keep the chosen version. Start at Wardrobe, an owned garment, Stylist, Home, or an event shortcut. Use one Builder and one Profile library. The main [journey design](FRA-03C_3_CUSTOMER_JOURNEY_DESIGN.md) defines global state semantics and recovery.

**A at mounted API level** covers Wardrobe owner CRUD, Generate/Compose, slot Candidates and Swap, Save and fresh owner reopen. **B at browser level** applies to completing the full slice. Prior browser activity showed sign-in, owner wardrobe and Builder surfaces. FRA-03B's mounted comparison demonstrated Save 201 and fresh-session reopen 200 with versioned score and explanation. Focused Flutter tests provide DTO, generation, swap and hydration evidence. Browser interaction designs here are proposals. Stable scoped saved IDs exist. Durable in-progress resume, budget in Builder, partial essential-slot outcomes and shared Module 4 customer guidance stay outside the slice. [API evidence](../validation/FRA-03B_CONTROLLED_INTELLIGENCE_COMPARISON.md) · [Browser evidence](../validation/FRA-02C_6_CONSOLIDATED_QUALITY_VERIFICATION.md).

## A. Wardrobe landing and garment context

| Trigger | Visible interaction | Controls, state and next destination |
|---|---|---|
| First load | “Loading your wardrobe…” | Block item actions until rows arrive. Keep existing filters if eligible. |
| First use / actual empty response | “Add your first garment.” Lead with manual add; photo import is optional. | Add garment → category/form. Build entry may explain the need for pieces. Confirmed empty state only after response. |
| Existing inventory | Owned inventory, available filters and Build an outfit. | Select garment → detail. Build uses canonical Stylist route; selected garment detail can pass the existing preferred ID. |
| Filter match empty | “No garments match your filters.” | Reset filters or change selection, preserve unfiltered inventory. |
| Read failure | “We couldn’t load your wardrobe.” | Retry read or return. Preserve filters and any valid scoped display with stale status. |
| Missing/foreign item context | “This garment is unavailable.” | Go to Wardrobe, do not indicate another owner or silently substitute a different item. |

Guests can add supported local inventory. Use the action boundary at Generate for current owner-only Builder processing. Guest-local garment IDs cannot pass as owned server IDs. Keep any dirty form in the correct branch while the guest browses.

## B. Garment intake

Reuse the category picker and Add/Edit form. Categories come from existing configuration. The current Flutter form requires garment type and color, derives the item name, and carries category from the previous step. Backend create requires name, category and color. Material/texture and photo are optional. Use currently supported controls and scoped read-only metadata where available. In Edit, initialize from existing item fields. Carry server-accepted data forward.

- **Manual entry.** Select category/type/color. Show specific invalid input and preserve optional values. Enable Save only when valid and idle.
- **Photo import.** Offer existing file/camera and extraction paths separately. Explain purpose before permission/submission, allow manual continuation, review extracted candidates before an explicit save. Display no photo confirmation if optional upload failed and only metadata was saved.
- **Saving.** Prevent a second submit while pending. Show success only once the actual local or owner operation succeeds. On failure retain values and photo only within current consent and session scope. On ambiguous commit, offer inventory inspection before retry.
- **Cancel.** Clean forms return to inventory/detail. Dirty forms offer Stay or Discard; tab switching retains only valid memory state. Stop active camera when leaving. Existing item deletion stays on detail with confirmation and changes the inventory only after success.

[Form and validation](../../newproject/flutter_application_1/lib/features/wardrobe/presentation/add_wardrobe_item_screen.dart) · [Wardrobe schema](../../backend/app/api/schemas/wardrobe.py).

## C. Outfit Builder request

| Input | Current contract | Design interaction |
|---|---|---|
| Occasion | `occasion`; exact supported handoff can preselect; fallback `casual` | Show selected temporary context. Preselected event occasion remains editable. Unmapped title does not populate occasion. |
| Mood | `mood`; fallback `confident` | Existing options, show only the submitted value and origin. |
| Fit | `fit`; fallback `regular` | Existing options. No promise that every garment fit is known or enforced. |
| Color palette | `colorPalette`; fallback `monochrome` | Existing options; compatible evidence depends on returned result. |
| Query | Trimmed optional text; nonempty text independently enables Build | Allow description without answering all four controls. Do not imply that every instruction can be enforced. |
| Event context | Optional `eventId` and `eventTitle` travel in Flutter context | Show a context chip when valid. Mounted request does not send these as event-policy inputs. No inferred dress-code or date guarantee. |
| Preferred garment | Optional preferred ID maps to `preferredItemIds` | Show the available owned garment and allow existing alternative route if it is stale. Preference does not guarantee inclusion. |

All four structured selections or a nonempty query activate the current action. For query-only or mixed input, label unselected structured values as defaults if shown and avoid storing them as profile facts. Current fallback values are code behavior, not preselected options. Return to edit instead of silently changing request values. No new controls for budget, hard constraints or personal attributes. Existing weather context can travel where already supplied by the caller. [Builder source](../../newproject/flutter_application_1/lib/features/outfit_builder/presentation/build_outfit_screen.dart).

## D. Generation

Submit explicitly. Guests receive the existing owner action prompt before the generation branch. The processing screen starts Compose once for this entry, forwards a valid composition and honors its no-result and failure outcomes. The source has a single Generate fallback for compatible no-result-wrapper/test-double cases after those branches. Mounted Generate is independently verified. Treat transport failures as failures rather than silently issuing another request.

| State | Customer feedback and recovery |
|---|---|
| Processing | “Building an outfit from your wardrobe…” Disable repeat taps. Back navigates to input and suppresses late view changes. Server cancellation requires actual support, so safe back carries no claim of canceled processing. |
| Transport/validation failure | Keep accepted inputs and indicate retry or edit based on actual error. Revalidate auth before retry. |
| Insufficient eligible pieces | On supported reason, name known shortage. Open Wardrobe or edit choices. During return preserve valid in-memory inputs and require explicit submit. |
| No eligible result | Explain that a complete outfit is unavailable for this request. No save, swap or essential-slot partial result. Retry after a deliberate change. |
| Success | Move once to returned result. Preserve typed request, candidates and active context. Back returns to editable input. |

[Generation screen](../../newproject/flutter_application_1/lib/features/outfit_builder/presentation/outfit_generation_screen.dart) · [Mounted router](../../backend/app/api/routers/outfits.py).

## E. Recommendation result

Show the actual recommended owned pieces first, then requested context and actual decision evidence. Display the requested occasion even when it contributed zero. A confirmed preference and request may both participate in the current legacy rules. Attribute contributions only as returned. Unknown evidence is distinct from disagreement. State limitations at the place they affect the decision.

Compatibility uses existing source/version and denominator. Display normalized units where appropriate and signed raw score contributions separately. Never interpret compatibility as probability, confidence, calibrated suitability or approved FFO validation. Use one clear Save action when valid. Alternatives and Swap remain secondary actions, with details for supporting evidence. Missing media gets an item fallback. Lost extras return to Builder, while historical records hydrate through Profile. [QC-01](../validation/FRA-02C_2_EXPLANATION_INTEGRITY_IMPLEMENTATION.md) · [QC-02](../validation/FRA-02C_3_SCORE_REPRESENTATION_IMPLEMENTATION.md).

## F. Alternative selection

Compose supplies multiple outfit candidates when eligible. Existing selection changes the active recommendation client-side with the candidate's pieces and evidence. `POST /v1/outfits/candidates` supplies **replacement garments** for a slot and is not a separate full-outfit ranking. Compare real memberships and context. Preserve current selection until the customer chooses another. No alternatives leaves current actions available. Failed generation/regeneration or candidate retrieval retains the previous active result when still valid and shows the applicable retry. Dismiss without changing the current result. [Recommendation screen](../../newproject/flutter_application_1/lib/features/outfit_builder/presentation/outfit_recommendation_screen.dart).

## G. Slot swap

Select a slot → open existing swap sheet → load eligible replacements → choose a replacement → await recomputed response. Identify the affected garment and show other slots unchanged under the existing contract. Replace active state only after success; show actual evidence and compatibility changes using comparable score semantics. During load or POST, disable conflicting choices and Save. On empty replacements, allow Close with the original result. On failed swap, keep the original and allow eligible retry. Dismissal by explicit control, keyboard or sheet gesture restores focus and suppresses late changes from closed context. [Swap sheet](../../newproject/flutter_application_1/lib/features/outfit_builder/presentation/widgets/outfit_slot_swap_sheet.dart).

## H. Save chosen recommendation

Save sends the current selected result and `sourceContext: outfit`. Disable duplicate clicks while waiting and on confirmed success for the same active result. A successful response enables the existing Saved Looks follow-up; prefer an owner-scoped detail link when a returned ID is available through existing state, otherwise use the library. Keep the result visible when returning.

The backend requires `Idempotency-Key` and uses it within the owner save flow. A replay with the same key can return the previous record under that contract. Current Flutter generates a fresh key per attempted save. A manually retried attempt after a lost response has no general same-key guarantee. On uncertain outcome, offer View Saved Looks to check before saving again. A definite failure keeps the recommendation available. Foreign/malformed component IDs fail closed and do not save. The save records a snapshot and existing signal, with no wear logging. [Save handler](../../backend/app/api/routers/outfits.py#L155) · [Flutter Save](../../newproject/flutter_application_1/lib/features/outfit_builder/presentation/outfit_recommendation_screen.dart#L291).

## I. Saved Looks and fresh retrieval

Load owner library before declaring empty. Show dated historical items and surface unavailable records generically. Opening the existing URL with ID hydrates via scoped retrieval where eligible, including a fresh owner session without the original result extras. Prefer the archived snapshot for historic pieces, score source/version and explanation. Preserve unknown or legacy fields. An archived item may no longer be in Wardrobe. Treat client snapshot facts as historical display data with a limited trust boundary. Reopen does not update current recommendations, profile or history. Confirm removal and refresh the library after success; retain the record if removal fails. Empty library offers Builder. Local guest snapshots stay separate and cannot be used as owner evidence. [Saved Looks routes](../../backend/app/api/routers/looks.py#L329) · [Saved DTOs](../../backend/app/api/schemas/saved_looks.py).

## Service blueprint and existing DTOs

| Customer action | Visible frontend | Frontend state and validation | Existing API and DTO | Backend processing | Data read/write | Response and evidence | Feedback and recovery |
|---|---|---|---|---|---|---|---|
| Browse or inspect | Wardrobe and item detail | Load plus owner, guest-local or unavailable scope | GET `/v1/wardrobe/items` → `ListEnvelope`; GET `/v1/wardrobe/items/{item_id}` → `WardrobeItem` | Owner scope and item validation | Wardrobe read, local branch separate | Guarded reads A, list shown in browser | Empty/add, retry or generic unavailable |
| Add/edit/remove garment | Category/form/detail, removal confirm | Type/color, optional media, pending operation | POST `/v1/wardrobe/items` `WardrobeItemCreate`; PATCH item `WardrobeItemPatch`; POST/PATCH → `WardrobeItem`; DELETE item → 204 | Validate category and scope, sparse patch or scoped delete | Item write and supported media links | Guarded persistence A, full browser writes B | Confirm only after response; preserve form or inventory on failure |
| Build with current inputs | Processing | Validate action and owner, keep request in memory | POST `/v1/outfits/compose` `OutfitCompositionRequest` → `OutfitCompositionResponse`; POST `/v1/outfits/generate` `OutfitGenerateRequest` → `OutfitRecommendation` | Mounted selection/scoring from owner wardrobe and consumed preferences | Scoped reads, no profile change | Mounted 200 or 204 with applicable reason A | Result or edit/add recovery |
| Browse outfit alternatives | Candidate selector | Payload from composition, local active index | No write for selection; `OutfitCandidateResponse` entries | No new ranking on selection | Transient selection only | Mounted Compose A, Flutter selection coverage | Update actual selected result or keep previous |
| Inspect slot replacements | Swap sheet | Current slot and eligible request | POST `/v1/outfits/candidates` `OutfitCandidatesRequest` → `OutfitCandidatesResponse` | Scope candidates to owned wardrobe and current request | Owner wardrobe read | Mounted 200 A | Options, no match, or retry/close |
| Replace a garment | Swap in progress → updated result | Selected replacement and current slots | POST `/v1/outfits/swap-slot` `OutfitSlotSwapRequest` → `OutfitSlotSwapResponse` | Validate ownership and slot, recompute reasons and score | Owner wardrobe read, no garment mutation | Mounted 200 and isolation probes A | Show changed slot; recover to unchanged current result |
| Save | Recommendation Save | Active result, no pending duplicate, owner and idempotency key | POST `/v1/outfits/saved` `SaveLookRequest` → `SavedLook` | Fail closed on component scope, existing transactional save/signal and idempotency | Saved record and signal using existing use case | Mounted 201 A | Saved / check library after uncertain outcome |
| Reopen/remove | Profile library and history detail | Valid owner session and stable ID | GET `/v1/looks/saved` → `SavedLookList`; GET `/v1/looks/saved/{saved_look_id}` → `SavedLook`; DELETE same detail path → 204 | Owner filter and lookup/delete | Scoped read/delete | Mounted fresh owner reopen A, browser B | Preserve historical evidence, unavailable fallback or confirmed removal |

Backend source: [Wardrobe router](../../backend/app/api/routers/wardrobe.py), [outfit schema](../../backend/app/api/schemas/outfits.py), [Wardrobe schema](../../backend/app/api/schemas/wardrobe.py), [saved schema](../../backend/app/api/schemas/saved_looks.py).

## State transitions

```mermaid
stateDiagram-v2
  [*] --> Wardrobe
  Wardrobe --> GarmentForm: Add or edit
  GarmentForm --> Wardrobe: Saved or canceled
  Wardrobe --> Builder: Build
  Builder --> Entry: Owner needed
  Entry --> Builder: Revalidate and review
  Builder --> Processing: Explicit submit
  Processing --> Builder: Failure, intentional back or edit
  Processing --> Wardrobe: Insufficient eligible items
  Processing --> Recommendation: Valid result
  Recommendation --> Recommendation: Select or swap successfully
  Recommendation --> Saving: Explicit save
  Saving --> Recommendation: Confirmed or failed
  Recommendation --> Library: Explicit view
  Library --> Historical: Scoped record ID
  Historical --> Library: Back or confirmed remove
```

```mermaid
stateDiagram-v2
  [*] --> CurrentResult
  CurrentResult --> LoadingOptions: Select slot
  LoadingOptions --> Options: Eligible replacements
  LoadingOptions --> CurrentResult: Empty, error or close
  Options --> Swapping: Choose replacement
  Options --> CurrentResult: Cancel
  Swapping --> CurrentResult: Recomputed result on success
  Swapping --> Options: Retryable failure, original unchanged
```

## Copy, acceptance and browser verification

| Case | Proposed copy or acceptance check |
|---|---|
| Empty inventory and add | “Your wardrobe is empty. Add your first garment.” Confirm category/type/color and optional photo. Verify owner save plus guest local isolation. |
| Builder request | “Describe the outfit you want, or choose all four options.” Exercise structured and query-only requests, source defaults, event prefill and available preferred item. |
| Processing or no result | “Building an outfit from your wardrobe…” “No complete outfit matched this request.” Verify 204 and no partial cards, duplicate prevention and safe Back. |
| Result evidence | “Occasion requested: Office.” Show supported actual contribution separately. Verify QC-01 and QC-02 across alternative, swap and historical screens. |
| Alternatives and swap | “No other outfits are available.” “No replacements are available for this slot.” Verify cancel, failed lookup, unchanged slots and focus restore. |
| Save | “Saved to Saved Looks.” “We couldn’t confirm the save. Check Saved Looks.” Verify pending controls, one success for one intent, failure and ambiguous outcome. |
| Fresh owner restore | Open archived record after logout and fresh sign-in. Refresh the stable URL. Switch to another account and confirm generic unavailable behavior using synthetic accounts. Verify removal and no replay. |
| Auth and failure paths | Verify guest-to-sign-in interruption, cancel, expiry and switch without displaying prior owner data or replaying writes. Use gated test environment and consented synthetic inputs. |
| Width and accessibility | Replay at narrow and wide, check keyboard/screen-reader path, error announcement, modal focus, reduced motion and scaled text. |

Wireframes should show ready, pending, empty, no-result, recoverable failure, cancel, confirmed save and historical states. Include role and authority labels, actual evidence, request chips/default origin, action order, alternates/swap states and accessible focus/scroll requirements. Keep Digital Atelier and the existing visual card family. Layout and styling stay for separately authorized C.4.
