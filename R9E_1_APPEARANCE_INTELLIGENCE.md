# R9E-1 — Appearance Intelligence

## Outcome

No knowledge records or evaluator code changed. The reusable face corpus representation is not authorized, while the existing hairstyle, grooming, and color evaluators already preserve the requested input distinctions and evidence gates. The verified paths below show bounded behavior; they do not establish customer readiness for draft appearance knowledge.

## Face representation and founder decision

The 21 KE5 candidates from R9Q-D remain research notes, not canonical corpus records. Existing face-shape profile values are Module 2 vocabulary and are not FFO terms. The importer has no face record type or retrieval path. Assigning face-only content to hair or grooming would misstate its identity and bypass RG-01/AD-1.

Minimum bounded representation amendment: add an explicitly typed, reusable `face_characteristic` term/claim path with canonical identity, label/aliases, observable descriptive attributes, source/provenance, confidence/support status, limitations, and review state. Retrieval must be descriptive only. It must not encode measurements, ideal proportions, attractiveness, or hairstyle/beard suitability. This needs schema/importer/resolver support; current authorized representation is insufficient.

Exact founder/architecture decision required: **K5-D5 — authorize a standalone face entity and descriptive retrieval, or retain the current linked-completion-only policy.** If authorized, the written scope should explicitly amend RG-01/AD-1 to add the bounded record path above. Keep proportion and symmetry candidates collection-only until **K5-D11** either retains that hold or approves a named observation protocol with pose and lighting caveats. K5-D1 currently permits descriptive linked completion only; its approval is not authority for standalone face identities. No face work was staged.

## Six practical checks

| Scenario | Actual Module 2 input | Knowledge/evaluator behavior | Result and limits |
|---|---|---|---|
| 1. Low-maintenance professional hairstyle | R4B pilot low-maintenance profile and candidate set; maintenance demand is checked only where candidate demand exists. | Existing R4B consumed `term-hair-classic-pompadour`, `term-hair-classic-side-part`, `term-hair-brushed-up-undercut`, `term-hair-textured-quiff`, and `rule-hairstyle-natural-side-part-placement`. Its scores changed from 0.94/0.87/0.82/0.78 to 0.94/0.90/0.89/0.85; ordering/top stayed the same. | **Partial.** A bounded pilot signal was consumed; it did not change the winner. Numeric maintenance demand is absent from authorized candidate records, so D2.3 returns `POLICY_BLOCKED` under POL-18 rather than treating zero available minutes as incompatible. Draft pilot signal remains non-customer eligible. |
| 2. Known length and growth-direction constraints | D2.3 accepts confirmed `hair_length_cm`, regional lengths, `hair_growth_direction`, `cowlick_present`, texture, and density as distinct fields. | Existing evaluator mechanism tests exercise length, regional construction, growth direction and cowlick feasibility using explicitly synthetic candidate constraints. | **Partial / mechanism-only.** Personal fields are consumed and constraint statuses are computed, but synthetic specs are test fixtures, not real style advice. Without an authorized real candidate construction requirement, a customer result remains unknown or policy-blocked. Curl pattern is not substituted for strand texture or density. |
| 3. Missing appearance information | Missing hair texture, density, length, and growth direction remain absent in the D1 boundary. | D2.3 preserves missing states; no attribute is inferred. Real FFO texture/maintenance claims remain ineligible where their evidence status is insufficient. | **Demonstrated uncertainty handling.** No appearance-based suitability is established; the evaluator returns unknown/blocked dimensions. |
| 4. Uneven beard growth coverage | D2.4 receives the supplied coverage profile only when present and confirmed; coverage is separate from density and length. | Existing D2.4 synthetic mechanism test verifies sparse density/coverage/length/growth constraints. The real draft knowledge path consumes no FFO guidance fields and candidate customer eligibility stays false. | **Partial / blocked for personalized suitability.** The real evaluator preserves supplied uneven coverage, but does not rank a style from it. Synthetic results are not portable customer recommendations. D7 remains informational-only for unsupported suitability. |
| 5. Color coordination with explicit preferences | R9E-0C matched contexts: navy, white, and no declared color preference; same wardrobe candidates and office occasion. | D6/D5 consumes component `supported_compatible` findings from explicit `preferredColors`; existing general coordination uses `term-navy`, `term-beige`, and `rule-color-relationships-and-combinations`. | **Demonstrated preference path.** Navy preference selected navy shirt 711 / `look_3ca4d7338bc5ebfc`; white preference selected white T-shirt 714 / `look_3eefc36b755f019d`; no preference retained navy shirt 711 under deterministic tie order. The preference acts only on the verified compatibility tie. It is not complexion suitability. |
| 6. Personal-color suitability without complexion evidence | Skin tone and undertone are missing/unknown; no reliable confirmed complexion is supplied. | D2.5 personal-color/skin relationship path retains `skin_undertone` unknown. Draft `rule-color-personal-harmony` cannot establish customer eligibility. | **Blocked by design.** No inferred undertone, suitability score, or complexion-ranked recommendation. General palette coordination and explicit color preference remain available independently. |

Knowledge IDs above are actual IDs found in the R4B/R9C/R9E reports or existing evaluator tests. Where a scenario uses synthetic construction constraints, those are explicitly labeled test-only; they are not claimed as collected knowledge or customer evidence. The six checks do not establish an overall accuracy rate.

## Domain readiness and remaining gaps

- **Hairstyles:** Module 2 preserves appearance fields and D2.3 evaluates them against candidate constraints. R4B has a real controlled draft signal pilot, with no winner change in the low-maintenance case. Candidate construction and numeric maintenance evidence remain the limiting factors; no broader ranking activation is justified.
- **Beard/grooming:** input boundaries distinguish presence, density, coverage, length, and growth. Actual FFO draft guidance remains blocked from D2.4 consumption and D7 personalized suitability. Keep requests informational-only until evidence eligibility is approved.
- **Colors:** explicit preferences and general coordination are separable and consumed through existing D5/D6 paths. Complexion-based suitability is still unknown without confirmed evidence and eligible rules.
- **Face:** no canonical FFO representation, no retrieval, no evaluator connection. Await K5-D5/RG-01/AD-1 decision. K5-D11 is additionally required for proportions/symmetry protocol claims.
- **Eligibility:** development knowledge stays draft-only; no customer eligibility change or production activation occurred.

## Files and verification

- Added this report and updated `CURRENT_STATE.md`.
- No source code, knowledge records, archive, or customer eligibility changed.
- Final affected tests: **39 passed** across `test_hairstyle_evaluation.py`, `test_grooming_evaluation.py`, `test_skin_evaluation.py`, `test_recommendation_intelligence.py`, `test_explanation_intelligence.py`, and `test_r4_dev_decision_integration.py` (503.39 seconds). Pytest emitted one non-fatal Windows cache permission warning (`WinError 5` writing `.pytest_cache`).
- No commit or push.

## Deferred scope and risk

Skipped new face schema/importer/resolver work pending the required founder decision, and skipped new evidence collection. Main risk: internal D2.3/D2.4 mechanism checks do not imply production personalization readiness; face, beard suitability, and complexion-based personal-color suitability remain gated.
