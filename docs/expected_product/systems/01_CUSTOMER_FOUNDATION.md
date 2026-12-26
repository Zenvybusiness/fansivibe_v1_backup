# D03-R1.1 — Customer Foundation Functional Architecture

Status: Founder approved, 26 December 2026. Expected architecture, not implementation evidence. Preserve D01, D02-R1, D03, D04-R1 and all approved UI/UX. This functional elaboration does not recover the exact original D03 subsystem identifiers. No code changes authorized.

## Scope and definition method

Four systems, 27 functional subsystem identifiers, eight combined layers and 18 rules. Each system covers identity/purpose, product contribution, boundaries, subsystem inventory, subsystem functionality, inputs, processing, outputs, ownership, internal coordination, external dependencies, intelligence participation, customer states, recovery, acceptance and extensibility. Physical schemas and transport belong to D06; exact feature requirements D05; journeys D07; thresholds D08.

## S01 — Identity & Account

Purpose: establish who the customer is, authorize operations and maintain consistent ownership across devices and tabs. Does not own preferences, appearance, wardrobe or decision algorithms.

| ID | Function | Input | Processing | Output / rule |
|---|---|---|---|---|
| S01.01 | Customer identity | Verified account | Resolve existing or establish unique identity | Stable ID; reinstall must not create a new identity |
| S01.02 | Authentication | Supported credentials/provider response | Validate account and authentication | Authorized identity or failure; deny protected access on failure |
| S01.03 | Account management | Creation/update | Validate requirements, uniqueness, permitted changes | Account status; no automatic unverified duplicate merge |
| S01.04 | Session management | Auth result/session | Validate ownership, validity, expiration; restore/invalidate | Authorized session; expired sessions cannot authorize |
| S01.05 | Ownership association | Authorized operation | Associate authenticated identity | Customer-scoped operation; client ID alone is not proof |
| S01.06 | Account isolation | Identity/resource | Coordinate authorization with domains and S23 | Allow or deny; identifier changes cannot expose other accounts |
| S01.07 | Account lifecycle | Logout/switch/deletion | Invalidate sessions, clear local state, coordinate domain lifecycle | Updated account/session; logout differs from deletion |

Execution: S22 initialization → S01 session check → authentication/identity resolution → authorized context → domain retrieval. S01 owns identity, account status and session state; S20 supports persistence, S23 security. S02–S05 and S16–S19 own their respective domain records. S09 receives authorized identity; S13 scopes workflows; S22 restores/clears state; S24 monitors failures. Basic authentication does not require M2–M5 or AI.

New customer: establish identity through approved experience; guest only if supported. Returning: resolve same identity and restore authorized data. Expired session: stop protected operations, reauthenticate and restore eligible workflows. Switch: invalidate old context and load new account. Deletion: verify authorization, coordinate owners and retention, invalidate sessions; track incomplete work without false completion. Interrupted registration must not create unintended duplicates; network failure must not report success; ownership mismatch rejected.

Acceptance: correct returning identity, valid authorization, account isolation during switching, correct cross-device data, safe interrupted registration/session expiration, coordinated deletion. Extensibility: additional approved authentication methods/devices without separate identities; no new methods approved here.

## S02 — Customer Profile

Purpose: represent reliable explicit profile, preferences, lifestyle and persistent constraints; customers with similar appearance may have different preferences. S02 owns explicit records, M2 derived understanding; S03 appearance, S04 situational context, S18 progress records.

| ID | Function | Input | Processing | Output / rule |
|---|---|---|---|---|
| S02.01 | Profile management | Authorized attributes | Validate and persist supported fields | Current profile; unknown remains unknown |
| S02.02 | Preference management | Explicit/authorized update | Represent value, strength, scope, metadata | Preferences; inference cannot silently replace confirmed preference |
| S02.03 | Lifestyle management | Relevant routine/environment | Classify relevance and lifetime | Persistent lifestyle context; justified collection only |
| S02.04 | Persistent constraints | Ongoing limitations | Distinguish mandatory from ordinary preferences | Persistent requirements; temporary interview constraint not permanent |
| S02.05 | Profile correction | Authorized change | Validate, update authoritative record, invalidate affected context | Corrected profile; no superseded preference as current |
| S02.06 | Information metadata | Attributes/evidence | Maintain source, status, confidence where applicable, freshness, scope, version | Reliability-aware records; existence does not prove correctness |

Example: classic clothing, explicit source, confirmed, persistent, preferred not mandatory, owner S02; consumers M2, Discover, Stylist, decisions. Saving classic outfits is inferred interest, not confirmed preference or dislike of other styles. A party streetwear request is S04 context and does not overwrite classic preference. Explicit correction updates future context.

Coordination: S01 identity; S04 current context; S08 discovery; S09 interprets; S11 evaluates through context; S14 approved acquisition; S19 evidence; S20 persistence; S23 privacy. Explicit input → S02; behavioral evidence → M2; M2 assembles relevant context for feature/M4. Missing preference allows general/conditional help; conflicts resolve scope/source/relevance; stale lifestyle reconfirm only if material; failed writes not reported successful; unsupported attributes handled under supported model; customer correction overrides contradicted inference.

Acceptance: persist/reuse explicit preferences; distinguish inference; separate temporary requests; corrections affect decisions; minimize collection/sharing; cross-device consistency. Extend approved preference/lifestyle types without independent feature profiles.

## S03 — Appearance

Purpose: maintain structured reliable current appearance attributes for suitability; not the decision engine. M4 evaluates with M2/M3/M5.

| ID | Function | Input | Processing | Output / rule |
|---|---|---|---|---|
| S03.01 | Attribute management | Validated information | Classify domain/source/reliability/freshness | Structured record; unknown differs from estimate |
| S03.02 | Hair information | Manual input/supported analysis | Represent supported hair type, length, characteristics | Relevant hair context; images cannot reliably establish every attribute |
| S03.03 | Beard information | Manual/visual observations | Represent supported facial hair attributes | Beard context; suggestion is not current beard |
| S03.04 | Facial attributes | Authorized manual/visual input | Represent supported attributes with uncertainty | Facial context; estimates not verified measurements |
| S03.05 | Body and fit | Relevant supported measurements/fit input | Validate and represent applicable information | Fit context; no invented exact measurements or unrelated requirements |
| S03.06 | Photo acquisition | Authorized image | Check requirements, permission, usability | Image reference or rejection; no unrestricted retention/reuse |
| S03.07 | Appearance analysis | Usable authorized image/manual input | Supported analysis, validate outputs, preserve uncertainty | Observations/estimates; AI not automatically confirmed |
| S03.08 | Appearance correction | Explicit correction/confirmed change | Update affected records, invalidate stale context | Current attributes; selection is not actual haircut |

Find My Hairstyle: retrieve existing S03/M2 information → identify missing task attributes → approved photo or manual path → validate/classify → M2 context → M3/M4/M5. General exploration requires no personal attributes; personalized guidance checks material missing information and may be conditional. Known hair plus estimated facial attributes can be potentially task-ready, with uncertainty retained. D05 defines exact requirements.

S03 owns structured current appearance; S20 authorized media persistence; S23 privacy. Confirmed wavy hair, estimated face shape, uncertain density, unknown length, historical haircut and desired haircut are distinct; desired haircut is intention. Dependencies: S01 ownership, S02 preferences, S04 intention, S06 knowledge via interfaces, M2 interpretation, M3 applicability, M4 suitability, M5 quality, S13 orchestration, S14 interaction, S19 corrections/outcomes, S20–S23 infrastructure.

Recovery: unusable image → supported alternative; provider unavailable → manual/limited guidance; conflict → source/confidence/correction; missing → task readiness; stale → reconfirm when material; rejected estimate → correction; failed persistence → no false success.

Acceptance: general exploration without profile, supported photo/manual paths yield structured info, estimates distinct, authorized reuse, corrections affect decisions, selection not actual change, protected photos. Extend approved analysis through controlled providers; no new simulations or photo requirements approved.

## S04 — Intention & Context

Purpose: represent what customer needs now, current objective, occasion and situational constraints; not permanent preferences or decision execution.

| ID | Function | Input | Processing | Output / rule |
|---|---|---|---|---|
| S04.01 | Intention management | Request/approved selection | Represent objective and customer/task association | Structured intention; not automatically permanent goal |
| S04.02 | Occasion management | Event/situation | Represent relevant known/missing attributes | Occasion context; no invented dress code |
| S04.03 | Situational constraints | Budget/ownership/comfort etc. | Classify mandatory versus ordinary preference | Task constraints; enforce owned-only if required |
| S04.04 | Intention lifecycle | Creation/completion/cancellation/expiration | Apply permitted transition | Current status; expired not reused silently |
| S04.05 | Context restoration | Resume request/prior context | Validate ownership, freshness, applicability, workflow | Restored context or clarification; no stale context as current |
| S04.06 | Context handoff | Authorized feature transition | Transfer relevant intention/constraint references | Consistent task context; no accidental loss/duplication/replacement |

Example: office presentation tomorrow, create complete outfit, owned-only mandatory, dress code unknown, active intention, authorized identity and workflow reference; resolve tomorrow to applicable date. S04 owns active intention, occasion and situational constraints; S02 persistent preferences, S18 long-term progress goals, S13 workflow state, decision/looks services recommendations.

Logical lifecycle: created → active → completed/cancelled/expired; active may suspend and resume if valid; suspended may cancel or expire. Internal states, not new screens; exact expiry policies separate. Dependencies: S01 ownership, S02 persistent context, M2 interpretation, M3 occasion knowledge, M4 objective evaluation, M5 constraint checks, S13 orchestration, S14 Stylist, S15 Home, S16–S17 looks/actions, S20–S22 persistence/communication/restoration.

Example confirmed streetwear preference: formal interview prioritizes established formal requirements; party evaluates streetwear suitability; office clarifies dress code if material; everyday uses relevant preference. Owned-only with no valid combination returns limitation, not invented ownership. Persistent preference unchanged. Ambiguous request clarify material uncertainty; missing occasion conditional or ask; incompatible requirements clarify; expired context exclude unless validly reactivated; interruptions restore via S13/S22; prevent unintended duplicate submissions; failed handoff preserve original and recover.

Acceptance: correct customer association, separate persistent/situational, context survives eligible transitions, expired/cancelled not reused, mandatory constraints reach decisions, valid interrupted context restored. Extend approved objectives/occasions using same architecture.

## Combined functional layers

| ID | Responsibility | Participants |
|---|---|---|
| CF01 | Identity and authorization | S01 + S23 |
| CF02 | Information representation | S02 + S03 |
| CF03 | Current objective | S04 + S13 |
| CF04 | Progressive acquisition | S02 + S03 + S04 + M2 |
| CF05 | Reliability and consistency | S02 + S03 + S04 + M2 + M5 |
| CF06 | Task readiness/context assembly | S01–S04 + relevant domains + M2 |
| CF07 | Cross-feature continuity | S01–S04 + S13 + S20–S22 |
| CF08 | Evolution and correction | S02 + S03 + S19 + M2 + M5 |

Unified context contract: authorized identity, objective/requirements, relevant confirmed attributes, applicable inferred information, preferences/constraints, available resource references, missing/uncertain information, versions and readiness. S01 identity, S02 preferences, S03 appearance, S04 intention, S05 owned resources, S19 historical evidence. M2 assembles only task-relevant context; no facial photos for unrelated outfit tasks.

| Producer | Information | Consumer / effect |
|---|---|---|
| S01 | Authorized identity | S02–S04 ownership |
| S02 | Confirmed preferences | M2 relevant retrieval |
| S03 | Appearance | M2 relevant retrieval |
| S04 | Intention | S13/M2 objective |
| S02 | Correction | M2/affected workflows reassemble |
| S03 | Change | M2/affected workflows revalidate |
| S04 | Expiration | S13/Home/Stylist stop inappropriate reuse |
| S19 | Outcome evidence | M2/relevant domains controlled evolution |
| S01 | Switch/logout | S22/authorized services invalidate context |
| S23 | Deletion coordination | Owners apply deletion/retention |

Transport choices deferred to D06.

## Customer lifecycle scenario

1. First opening: identity not established, preferences/appearance unknown, no intention; approved initial experience, no false personalization (S01/S22).
2. Account established U001: limited/empty profile, unknown appearance; ownership without complete profile (S01/S02).
3. Find My Hairstyle: task intention, missing attributes; approved acquisition (S03/S04/M2/S13).
4. Information supplied: wavy hair, available facial attributes, relevant preferences; validate and assemble (S02/S03/M2/M5).
5. Recommendation: current appearance unchanged; knowledge, evaluation, quality, authorized decision record (M2–M5/S16).
6. Confirmed haircut: update actual changed attributes, preference evidence, complete/continue intention as applicable (S03/S19/M2).
7. Return for office outfit: same identity, relevant preferences reused, new intention, check wardrobe readiness; no unrelated hair questions (S01/S02/S04/S05/M2).
8. Continued use: correctable evolving profile, current/historical appearance distinguished, context changes; reuse reliable information and outcomes.

## Preliminary feature dependency matrix

| Feature | S01 | S02 | S03 | S04 |
|---|---|---|---|---|
| Home personalization | Identity | Preferences | Conditional | Current context |
| Today's Look | Identity | Preferences | Conditional | Daily intention |
| Discover general | Conditional | Not required | Not required | Conditional |
| Discover For You | Conditional | Relevant preferences | Conditional | Conditional |
| Find My Hairstyle | As required | Relevant preferences | Core input | Hairstyle intention |
| Beard guidance | As required | Relevant preferences | Core input | Grooming intention |
| Outfit Builder | As required | Style/fit | Conditional | Occasion/constraints |
| Wardrobe management | Ownership | Conditional | Not required | Not required |
| Saved Looks | Ownership | Not required for saving | Not required for saving | Optional association |
| Style Progress | Ownership | Relevant profile | Conditional | Relevant objectives |
| Me | Account | Profile management | Where supported | Not generally required |

Change effects: preference correction changes future personalization; hair correction changes evaluations; confirmed haircut updates appearance; interview creation/completion changes active context; logout/switch clears protected runtime state; removed wardrobe item triggers resource revalidation. Historical recommendations not silently rewritten; current applicability may change.

## Quality and efficiency

Measure identity correctness, verified information correctness, freshness, objective interpretation, readiness accuracy, unnecessary repeated questions, retrieval relevance, cross-feature consistency, recovery, privacy/isolation, processing efficiency and customer continuity. D08 sets numerical thresholds; no measured implementation claims.

## Architectural rules

- CF-R01 One consistent logical identity.
- CF-R02 Authorize every protected operation.
- CF-R03 Authoritative domain ownership.
- CF-R04 No fabricated unknown facts.
- CF-R05 Distinguish confirmed, estimated and inferred.
- CF-R06 Progressive task-specific acquisition.
- CF-R07 No unrelated information requirements.
- CF-R08 Separate persistent and temporary context.
- CF-R09 Enforce applicable mandatory constraints.
- CF-R10 Corrections affect future relevant decisions.
- CF-R11 Selection, execution and outcome differ.
- CF-R12 Relevant authorized sharing only.
- CF-R13 Eligible cross-feature continuity.
- CF-R14 Prevent silent stale information reuse.
- CF-R15 Customer control and privacy.
- CF-R16 M2 interpretation does not replace domain ownership.
- CF-R17 Preserve approved UI/UX.
- CF-R18 Separate expected architecture from implementation evidence.

## Approval and review

Founder approved D03-R1.1 after presentation of the functional elaboration. Previously approved: four systems, D02-R1, M2 authority separation, frozen UI. Newly approved elaboration: subsystem IDs, input/process/output contracts, CF01–CF08, lifecycle/recovery rules and acceptance criteria. Review covers all four systems, contracts, ownership, cold start, returning continuity, evolution, combined layers, M2, communication, recovery, privacy, acceptance and preservation of baseline. No current implementation verified. Next: D03-R1.2 Appearance Domain. This Markdown consolidates the substantive requirements of the preceding response; interactive controls are represented as textual scenarios rather than reproduced verbatim.
