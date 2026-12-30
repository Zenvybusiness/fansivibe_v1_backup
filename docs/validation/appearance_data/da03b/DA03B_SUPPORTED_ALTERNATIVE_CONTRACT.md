# DA-03B Supported Alternative Contract

**Status:** existing internal capability and review contract; not a production authorization. **Version:** DA-03B / 1.0. No new recommendation engine or catalogue schema.

## Required meaning

- A **related** candidate shares a taxonomy, alias, aesthetic, or other FFO relationship. This is retrieval context only.
- A **supported substitution** is an explicit candidate change that preserves the requested goal and all protected constraints, has sufficient eligible evidence for its claimed difference, and passes the existing evaluator after the change.
- A related identity must not be labeled a substitute solely because it is close in name or taxonomy. A scoped substitution relationship is usable only when its FFO evidence is customer eligible under existing `is_rankable` and approval requirements.

## Existing execution path

1. Keep the original request, goal, customer context and constraints unchanged. Capture the original candidate's assessed findings/holds as the reason it failed or needs replacement.
2. Obtain alternatives only from an existing scoped candidate pool: explicit synthetic fixture, actually supplied customer-owned wardrobe, or operational catalogue retrieval subject to its existing filters. Never treat a knowledge relationship as proof that a commercial or owned candidate exists.
3. Replace only the named slot/component when using `OutfitRecommendations.substitutions`. Preserve all other slot identities and sources. Honor explicit excluded IDs.
4. Independently re-evaluate each replacement and revised outfit through the existing shared decision session. A candidate with a hard conflict, unresolved required constraint, missing required evidence, ineligible knowledge, unavailable catalogue state, or unmet budget/no-purchase/ownership boundary is not an accepted alternative.
5. Return a supported result only when the existing evaluator establishes it. Otherwise retain `unknown`, `blocked`/`conflict`, `requirements_unresolved`, `no_feasible_combination` or `no_alternative` as emitted by the existing contract, with the evaluator's supported reason and limitation. Ask for information only when an existing clarification contract identifies a missing answer.
6. Explain the actual change and relevant evaluated differences (including tradeoffs and unknown dimensions). Do not claim fit, comfort, stock, price, ownership, growth, maintenance demand or compatibility beyond supplied evidence.

## Domain applicability and limits

| Domain | Existing supported path | Boundary |
|---|---|---|
| Hairstyles | Hairstyle pilot evaluates named alternatives against explicit profile observations, preservation preferences and target checks. | It can withhold an alternative whose target check fails. It is not a product/identity candidate-pool selector. Insufficient length or an unanswered check stays unresolved. |
| Beard styles | Grooming pilot evaluates canonical alternatives against regional coverage and protected regions. | It may return a different supported style when coverage supports it; it cannot forecast growth or fill sparse regions. Current knowledge/review eligibility still governs use. |
| Garments | Existing garment guidance alternative evaluation can apply supplied candidates, owner/no-purchase and budget constraints, and report limits/unknown fit. Product recommendations assess candidates through M4. | A size label or related garment is not fit evidence. Missing price, source or measurements remains unknown or excludes the candidate as defined by the existing evaluator. |
| Footwear and accessories | Existing candidate fields and practical evaluators consume sourced construction/dimension facts and explicit restrictions. | POL-14/M4-8 block unsupported fit, cross-brand size inference and guarantees. A retrieved candidate is not a substitute when the relevant need cannot be verified. |
| Color and combinations | Existing color evaluator uses explicit preferences/exclusions and K9-supported relationships; outfit evaluator rechecks color and relevant combination dimensions. | Preferred color is a positive signal; a hard exclusion remains hard. Unknown colors or draft relationships do not establish harmony. |
| Outfit components and wardrobe | `recommend_outfits_internal` builds scored combinations from retrieved catalogue candidates and supplied/owner-scoped wardrobe items. `substitutions(slot)` returns only ranked one-slot changes with all other slot item IDs and sources unchanged. K11 `evaluate_alternative` re-evaluates explicit transformations and preservation constraints. | No purchase requires actual owned candidates. Catalogue candidates must pass retrieval/availability filters. No sourced pool means no alternative. Generated outfit evaluation does not prove customer-facing knowledge eligibility while gates are dormant. |

## Preservation and explanation rules

Keep the original goal, explicit exclusions, budget cap/currency, physical-feasibility requirements, occasion/dress requirements, ownership/no-purchase state, maintenance/time limits, comfort/safety restrictions, and FFO/catalogue eligibility. Do not relax or reinterpret a missing value as satisfied. Each explanation must distinguish a verified conflict from an unknown, name only supported candidate differences, and retain the evaluator's reason/limitation. If no candidate passes, report no suitable supplied alternative; do not manufacture one.

## Activation boundary

All FFO rule/relationship eligibility, catalogue publication, rights and existing K8–K13 gates remain authoritative. The synthetic equivalent fixtures used in isolated tests demonstrate evaluator behavior only. No draft knowledge, generated candidate, test fixture or unreviewed appearance image is promoted by this contract.
