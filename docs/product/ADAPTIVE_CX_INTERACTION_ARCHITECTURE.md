# Adaptive CX interaction architecture

CX2 proposal. Product behavior and screen placement are specified in the [blueprint](ADAPTIVE_CUSTOMER_EXPERIENCE_BLUEPRINT.md). Source and existing consumers are in the [CX1 register](ADAPTIVE_CUSTOMER_EXPERIENCE_MASTER_PLAN.md#3-traceability-register) and [Decision Engine G6 matrix](../backend/DECISION_ENGINE_ARCHITECTURE.md#g6-field-lifecycle-and-consumer-matrix).

## Smallest shared design

Keep feature repositories, FastAPI use cases and existing owner contracts. Extract common policy when a second real consumer needs it. WP1 needs a curated result, router continuation and explicit guest scope. It can ship before any shared extraction or evidence extension. Use existing Discovery ingress, E7A/E7B/E7C, appearance review and profile write paths. Decision Engine applies context, candidate eligibility, filtering, ranking and reason construction where approved. Keep conversation, image adapters and rules behind typed backend ports. Flutter chooses widgets from an allow-listed response shape.

```mermaid
flowchart LR
    UI["Feature screen and repository"] --> API["Feature use case and authorization"]
    API --> Resolve["Resolve owned or canonical target"]
    API --> Context["Read task context and eligible owner projection"]
    Resolve --> Interpret["Typed extraction or evidence interpretation"]
    Interpret --> Context
    Context --> Decide["Existing recommendation consumer"]
    Decide --> Select["Result with optional next action"]
    Select --> UI
    Select --> Review["Customer reviews a supported proposal"]
    Review --> Write["Existing versioned owner writer"]
    Write --> Context
```

### Contract boundaries

| Boundary | Minimum fields and behavior |
|---|---|
| Capture | Existing event identity where possible, action, target kind and ID, occurrence time, receipt time, task/correlation reference and approved metadata. Actor/session asserted by server. Reject foreign targets, malformed fields and timestamps. Retries preserve identity and semantic payload. Guest scope remains local or ephemeral under existing rules. |
| Resolution | Resolve canonical item/variant, ensemble, inventory item, approved pair or owned result and relevant metadata version. Attribute eligibility states are known, unknown, stale or ambiguous. Use availability and resolution when qualifying evidence; render a useful label even when learning cannot use the action. |
| Extraction | Separate typed task facts, observed run values and durable proposals. Include origin reference, supported field key, canonical value/unit, scope, validation and abstention reason. Use an allow-list and QA fixtures. Invalid model output or prompt injection in content cannot invoke a write or supply authoritative IDs. Avoid storing generic transcripts for extraction. |
| Temporary context | Scope to task or conversation, with explicit field presence and expiry bound to the use case. Use existing request DTOs where compatible. Date, location and weather maintain independent freshness. Add the four missing task inputs (activity, dress code, styling time and occasion budget) only when a consumer validates and uses them. |
| Proposal and update | Return a review card with human-readable change, source, scope, target field and expected owner version. On accept, reauthorize and revalidate, preserve omitted/clear/false/zero distinctions, and call the existing writer. Idempotent identity plus version/current-state checks prevent duplicate or stale commits. Conflict shows refreshed values and retained proposed choices. |
| Next action | Typed result and reasons, optional question/review/visual comparison, graceful fallback and retry status. Reasons derive from actual inputs used. Never compute uncalibrated confidence or use arbitrary new ranking weights. |

### Selection and lifecycle rules

Apply consent, owner and safety boundaries first. If a valid useful result exists, show it using task intent, eligible fresh owner values and stated assumptions. Reuse facts whose subject, freshness and consent match the request; do not overwrite durable profile data with task overrides. If a missing input makes results materially unusable, ask one grounded question with a default or exit when feasible. Offer visual comparison when visual recognition helps and matched assets exist, preferably after a result or on request. Ask for confirmation before durable writes, conflicting changes or protected operations. Learn only from approved attributable evidence that passes control cutoffs and removal protection. Abstain when source quality, target metadata or eligibility fails. Defer unrelated refinement and suppress skipped prompts in the task.

| Input | Lifetime and model integration | Consumers |
|---|---|---|
| “Navy for tonight” | S4/current task override, no durable write. | Today, Outfit or Stylist for current candidate where available. |
| “I usually prefer navy jackets” | Propose canonical supported S3 field only with accurate scope. If current fields cannot express the color/category association, use it in the task and avoid widening it silently. | Existing explicit preference consumers only after accepted compatible write. |
| Outfit image, garment image or face scan | Owned or ephemeral run per existing contract, with S5 provenance and abstention. Confirm inventory fields on add. Use selective appearance review for eligible S1/S6 promotion. | Wardrobe eligibility or applicable appearance rule after review/eligibility. |
| Favorite then undo | Reversal updates S7 active support. Follow E7B current positive groups, three distinct eligible targets in 90 days and bounded query. | Preference suggestion review and existing gated consumers. |
| Choose simulated look | Task-local intent or approved S7 look engagement. No S1 physical fact and no automatic S3. | Result comparison/revision. |
| “Keep my length” | Hard constraint in the transformation task when supported. Optional S2 preserve field or S4 boundary after explicit review. | Approved studio and goal workflows; offer generic examples or a written plan when preservation cannot be enforced. |

An impression means exposure. A click or redirect indicates navigation or interest. A save retains a look. A confirmed wear is a dated operational fact. Ownership establishes inventory availability. None alone confirms liking or purchase. An ensemble choice applies to the ensemble; attribute attribution requires controlled metadata or explicit scoped reason. Review authority and observation reliability remain distinct.

## Decisions requiring product approval

| Decision | Proposed policy |
|---|---|
| Guest continuation | Store a short-lived, allow-listed pending action with opaque IDs and validated return route. After authenticating, show the pending action and require confirmation for save/import or mutations. Recheck owner, consent, replay and expiry server-side. A mismatched actor or expired preview returns to a useful safe screen. Transfer only eligible records explicitly selected by the customer. |
| Session and durable scope | Default context to this task. Offer explicit “Use next time” only for supported, correctly scoped values. Keeping a dream outfit denotes saved inspiration unless the customer says otherwise. |
| Precedence (POL-18) | Consent, availability and enforced constraints apply first. Explicit current task override takes priority over compatible durable defaults. Authored current values outrank derived positive affinity. Incompatible durable preserve/exclusions surface a conflict for review; do not silently relax. Inferences never repopulate explicit clears. |
| Budget (POL-09) | Keep cap/currency/time scope explicit. Existing INR cap remains limited to its contract. Include only known, comparable totals in a within-budget claim, specify excluded fees and show uncertain pricing independently. If currency cannot be compared, ask or present clearly separated ideas. |
| Attribution and learning (POL-19/20) | Start with existing E7B policy. Evaluate controlled and explicit attribute comparisons in isolation before approval to affect durable suggestions. Enforce eligibility and learning controls on reads and derivation. Reversals and reset cutoffs remove support without rewriting unrelated operational records. |
| Frequency and interruption | No pre-value profile prompts. One optional follow-up per result interaction, with dismissal respected for the task. Offer stale checks after value and only when consequential. Test a longer cooldown with customers before persisting suppression beyond the task. |
| Correction and clear | Keep clear distinguishable from unknown, preserve removal protection and make correction immediately usable in affected views. Define operational deletion independent from evidence reset. |
| Imagery and quality | Label provenance at display, define controlled pair and appearance release gates, approve representative validation, consent, rights and sample scope. Generic imagery and job output cannot establish physical fit or guarantee outcomes. |
| Retention and erasure | Approve per-record timelines, purpose, access, deletion, guest expiry and erasure propagation before new sensitive persistence. Existing history gates remain separate; migration 0042 and production activation require separate authorization. |

Technical implementation can use existing route identities, repositories, owner-scoped use cases, cache versioning, typed turn parsing and conditional views. New event schemas, DTOs and derived eligibility tests belong only to the package needing them. A shared event bus, parallel profile, automatic durable model write or production history activation has no dependency in this plan.

## Seven implementation packages and full assignment

Each approved ID has one primary owner below. Supporting packages may reuse a capability without duplicating its implementation.

| Package and primary CX1 IDs | Frontend and backend scope | User Model, assets and Decision Engine | Tests, acceptance and external work |
|---|---|---|---|
| **WP1 · First useful look** — H01 H08 J01 J02 J03 J05 J07 J08 J10 | Entry outfit, optional photo/Explore, curated guest Home and authenticated return. Safe pending-action route with explicit save. Reuse Today, weather and generic curated recipes; no new inference. | Task context/guest-local and current owner reads. ED/OC; existing Today and curated fallback. Add timing without private payloads. | Route/widget tests for cold start, guests, auth/expiry and empty/offline; focused external mobile/web benchmark and customer pilot. Accept ≤2 actions, zero questions and an actionable fallback. Complete approved guest replay verification where applicable. |
| **WP2 · Daily refinement** — H02 H03 H04 H05 H06 H09 C05 | Destination and quick/polished sheet, tomorrow draft, pinned item swap and targeted scan/refine; shared anchor recipe for One Item, Three Looks. Extend existing use cases only for needed date/effort inputs. | S4 task context, S7 wear through existing confirmation. ED/OC/WD/JR; opportunity, occasion/weather freshness, compatible substitutions. | Fixtures for pinned pieces, effort/unknown weather and date rollover, partial candidates, cancel and recalc. Accept reasons, retained constraints and useful substitutes. Verify forecast degradation and curated tips with users. |
| **WP3 · Wardrobe utility** — H07 W01 W02 W03 W04 W05 W06 W07 W08 W09 C03 C06 | Item scan/manual review, fit note and wear entry, recap, packing, gaps, care and keep/replace; extend inventory/summary plus targeted packing composer. | Reuse operational wardrobe/wear. S4 travel, optional S2 upgrade goal. WD/PK/BF/JR/UP; item roles, label care and date/week rules. | Tests for sparse inventory, wear dedup/correction, uncertain extraction, pack constraints, missing care label and data isolation. Accept useful one-item path and honest counts. External extraction/care validation and accessibility. |
| **WP4 · Discovery and evidence** — D01 D02 D03 D04 D05 C04 E01 E02 E04 | Pair comparison, react/undo, assemble, intent and price cap. Resolve metadata and reuse ingestion; add approved new event semantics only as needed. | S7 bounded evidence, S4 cap and S3 review only through approved path. BA/DR/OC/UP; taxonomy coverage, image pair QC and priced totals. | Duplicate/out-of-order/reversal, unpriced and mixed-currency, control cutoffs, offline and owner tests. Accept clear controlled difference and usable browse when skipped. External catalog coverage, asset QA, pricing and customer comprehension. |
| **WP5 · Stylist and Profile adaptation** — A01 A02 A03 A04 A05 A06 A07 P01 P02 P03 P05 P06 P09 P10 C01 E03 E05 E06 E07 E08 J04 J06 J09 | Result/refine, typed extraction and review card, contextual controls, Style DNA Reveal. Shared selectors and existing writers/review; add outcome/ask tests. | S1–S7 via existing projection/writes. ST/DN/CO/JR; typed reasoning/card contract and vetted rationale. | Test temporary/durable scope, no silent writes, clear/409/account switch, no repeated known fields. Accept result without optional learning and understandable controls. External approved model extraction, fresh GET/PATCH integration and customer language study. |
| **WP6 · Appearance Studios** — P04 P07 P08 S01 S02 S03 S04 S05 S06 S07 S08 C02 | Studio hub, examples, reuse/capture gating, select observations, preserve/transform and maintenance goals. Reuse appearance/review endpoints with bounded studio-specific rules. | S1/S2/S4/S5/S6; HS/BS/GR/BF/CO/TR; eligible facial profile read, matched assets, care/time/palette and preserve checks. | Eligibility/consent, cancel/no-beard, partial review, clear, stale/account and unknown fixtures. Accept useful example without upload and selective review. External representative quality and consented QA, including Module 2 EXT-03/07/08/11–13 gaps as applicable. |
| **WP7 · Try-On comparison** — V01 V02 V03 V04 V05 V06 | Compare owned job results, saved/removed results and structured simulated reactions. Reuse submit/status/capabilities. Extend approved result reaction contract. | S7 scoped result intent. TO samples and approved job outputs. Stable comparable result IDs; no physical-fit input. | Auth, replay, duplicate, timeout, revoke, delete and simulated-fit isolation tests. Accept understandable virtual preview status and comparison. Verify provider budgets, rights, representativeness and degradation under separate approval. |

### Final integration and verification

Exercise guest browse → save handoff, Home → Wardrobe anchor → Stylist refine, Discovery → controlled reaction → Profile explanation, Studio → selective review → eligible reuse, and owned Try-On → result comparison → deletion. Verify contracts and screen links by CX1 ID. Cross-owner, consent, repeat, accessibility and slow/offline scenarios apply across all chains. Check observed relevance and latency against blueprint pilot targets on representative devices; release supported slices independently. Existing [Module 2 external checks](../validation/MODULE2_USER_MODEL_FINAL_CLOSURE.md) remain carry-forward, especially representative provider quality, 8C replay and separately gated EXT-04/05/09. All CX2 package tests and external checks described here are future work.
