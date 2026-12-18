# Fansivibe Wardrobe — Approved A01–A08 baseline (reconstructed reference)

**Status:** Documentation consolidation for B01 only; not a new product approval or implementation authorization. **Prepared:** 2026-12-18. **Source basis:** prior founder-approved decisions available in conversation context and the supplied B01 audit. The original full verbatim A01–A08 approval artifacts are not available as source files here. This document is a structured reconstruction, **not a certified verbatim transcription**. Missing exact acceptance wording is explicitly flagged for source confirmation.

## Governance and non-negotiable constraints

- Founder is sole authority for changes to approved scope, product, UX, architecture, tests, and implementation direction. Explain -> recommend -> request explicit approval -> act within approved scope -> verify. No automatic stage progression.
- Phase A A01–A08 approved at specification level; Phase B active. B01 is audit-only. No implementation or repository mutation is authorized by this package.
- Flutter native Android **and** iOS are release targets; web evidence is supplemental only.
- Preserve existing cream/forest design system and suitable working UI. Prototype is functional/customer-experience reference, **not** an instruction to replace current UI. Alignment, accessibility, responsive layout and interaction quality may be proposed, not silently changed.
- Five product tabs: Home, Discovery, AI Stylist, Wardrobe, Profile. Current displayed labels Discover/Stylist may remain pending founder review; do not change labels by assumption.
- Reuse existing FastAPI, User Model, professional fashion knowledge (FFO), Decision Engine, M1–M4 and shared capabilities where actually suitable. Do not invent parallel intelligence systems or assume existing implementation is verified.
- The local working environment lacks usable database and Ollama access; do not require them for source audit or claim live verification. Actual image understanding requires a verified vision-capable service.
- Account ownership, stable garment IDs, actual persistence acknowledgements, privacy, provenance, truthful unknown/error states and selective invalidation are required.

## A01–A08 approved scope summary

| Section | Approved decision | Source fidelity |
|---|---|---|
| A01 | Visual structure and customer flows; preserve functional experience, theme discussion deferred to actual UI audit. | Decision-level reconstruction |
| A02 | Fourteen functional responsibilities F01–F14 below. | Decision-level reconstruction |
| A03 | Intent, task-specific information sufficiency, decision dimensions, constraints/preferences, candidate pruning, uncertainty, actionable outcomes and reuse of existing intelligence. | Decision-level reconstruction; exact 17 AC texts not available |
| A04 | Stable garment IDs; create/edit/remove effects; outfit dependencies; selective invalidation; error/account boundaries. | Decision-level reconstruction; exact 19 AC texts not available |
| A05 | Home/Discovery/Stylist/Wardrobe/Profile role boundaries; preserve context, identity and ownership across tabs. | Decision-level reconstruction; exact 20 AC texts not available |
| A06 | Account-owned garment/outfit data; provenance, media roles, relationships, context/evidence, lifecycle, privacy and integrity. | Decision-level reconstruction; exact 24 AC texts not available |
| A07 | Flutter/FastAPI/DB conceptual responsibilities; API/AI orchestration, state, security, failure, performance, test, deploy and traceability. Exact routes/schema deferred until audit. | Decision-level reconstruction; exact 32 AC texts not available |
| A08 | Integrated expected-product baseline approved after interactive prototype review; existing UI is the visual source of truth, prototype functional reference. | Decision-level reconstruction |

## Functional requirements — F01–F14

| ID | Function | Approved expected behavior |
|---|---|---|
| F01 | Adaptive Overview | New, partial and returning states based on task-specific readiness; distinguish empty, loading and failure. |
| F02 | Clothing Collection | Photo, text and manual paths converge on confirmed account-owned garment records with progressive intake. |
| F03 | AI Clothing Extraction | Support one/multiple/worn garments, visible evidence, inspection, correction and explicit confirmation; require actual vision-capable service. |
| F04 | Text and Manual Entry | Independent manual creation; optional fields may remain unknown; description parsing must be reviewed before saving; physical quantities distinct. |
| F05 | Classification | Professional taxonomy separate from customer categories; one stable physical item may appear in multiple category views without duplicate counts. |
| F06 | Exploration | Account-owned browsing, search, filters, sort and honest empty/error distinctions; unknown attributes do not falsely match. |
| F07 | Item Management | Stable identity; details/edit/remove; selective invalidation; preview affected saved outfits, flag missing references rather than silently delete. |
| F08 | Clothing Matching | Owned garment-centred complements; distinguish structural compatibility, suitability, preference, context and feasibility; use existing intelligence. |
| F09 | Manual Outfit Studio | Customer assembles role-based outfit from owned garments, optionally evaluates, edits and saves; completeness not equivalent to suitability. |
| F10 | AI Outfit Creation | Personalized AI generation belongs to shared AI Stylist; Wardrobe can hand off selected owned items/context; no duplicate engine. |
| F11 | Outfit Recreation | Discovery reference identity -> owned matches, supported substitutes and missing pieces; original similarity distinct from compatibility. |
| F12 | Occasion Preparation | Preserve occasion and constraints across matching, Studio, Stylist and saved looks; no standalone duplicate engine required. |
| F13 | Saved Outfits | Stable account-owned outfit ID with actual garment-role links, source/context/evaluation; edit/reuse; removal flags broken references; save is not wear. |
| F14 | Wardrobe Insights | Unique physical counts and actionable, evidence-grounded combinations/versatility/gaps; no fabricated style/usage claims. |

## Cross-cutting rules (approved decision-level reconstruction)

1. **Decision model:** Structural completeness, compatibility, personal suitability, preferences, occasion context and feasibility must remain distinguishable; reference similarity is separate in recreation. No fabricated confidence/score.
2. **Information sufficiency:** Ask only for missing information material to the task. Unknown optional attributes remain unknown; derived/inferred/confirmed fields carry provenance.
3. **Identity:** One real garment = one stable account-owned physical item. Multiple views/categories must not multiply physical count. Guest/auth transition needs explicit isolation policy and verified persistence.
4. **Mutation:** Editing preserves ID; removal does not silently delete saved outfits; dependent records become reviewable. Selectively refresh affected recommendations/insights and preserve valid unrelated work.
5. **Outfits:** Saved outfit identity is separate from garment identity. Saving is not evidence of wearing. Manual Studio is not the AI Stylist generator.
6. **Discovery:** A reference is inspiration, not automatically owned clothing; original reference and customer-owned substitution must remain distinguishable.
7. **UX:** New, partial and returning states must be useful; failures cannot masquerade as empty inventory; preserve task context across navigation; responsive native mobile behavior.
8. **Verification:** Static UI, interaction, client connection, live operation and native verification are different evidence levels.

## Prototype reference — scope and limitations

The approved interactive prototype illustrated new/partial/returning overview; manual/photo/text entry entry points; browsing; garment detail/edit/remove; matching; manual role-based outfit composition; Discovery recreation; Stylist handoff; saved outfits; insights; and the five-tab relationship. It was **session-only simulation**, not a Flutter production implementation. It did **not** verify FastAPI, actual AI vision, FFO/Decision Engine, persistence, native Android/iOS, or authorization. Do not copy its mock algorithms or visual theme into production.

## Acceptance traceability limitation

Previous approval records indicate A03 (17 acceptance checks), A04 (19), A05 (20), A06 (24) and A07 (32). The original exact criterion wording and IDs are not all present as inspectable source artifacts in this session. **Do not manufacture 112 verbatim criteria.** The decision-level rules above can guide audit reconciliation, but formal per-criterion certification remains pending retrieval or founder confirmation of the original source texts.
