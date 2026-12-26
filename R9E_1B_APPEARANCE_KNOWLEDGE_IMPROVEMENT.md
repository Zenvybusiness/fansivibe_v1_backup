# R9E-1B — Appearance Knowledge Improvement

## Outcome

Implemented the approved bounded face representation and ingested nine active draft records through the existing workbook, fixture-authority, archive and resolver workflow. Face terminology is now retrievable for controlled internal inspection. Its records remain non-rankable, not customer eligible, and not explanation eligible. No evaluator was changed and no suitability gate was opened.

The broader requested research and knowledge expansion for hairstyle construction and personal-color guidance was not completed in this bounded pass. Existing R4B hairstyle pilot, D3 color coordination and D5 preference behavior were reused and measured where previously verified. The new grooming record is basic care guidance only; it does not establish beard-style suitability.

## Corpus and archive state

| State | Base | Active overlay | Merged/indexed | Verified archives |
|---|---:|---:|---:|---:|
| Before R9E-1B | 489 | 586 | 1,002 | 24 |
| After R9E-1B | 489 | 595 | 1,011 | 28 |

The development registry has 27 batch entries: 10 active and 17 superseded. All active overlay records remain draft. Seven terms and two rules are active additions; the three earlier face batches are retained as superseded history after correcting source-text encoding and narrowing one uncertainty statement. No authoritative record changed.

Adding the registered face schema changed the schema-inclusive base manifest from `ca75648d...` to `58b1e6fb...`. The existing 23 batches were metadata-rebound through new archive copies; their original archive files were preserved. Only report base bindings, manifest hashes, and registry archive pointers changed. Record bodies and batch identities remained intact. The final archive verification covers 28 registry archives, including the authoritative corpus archive.

## Face candidates and active records

| R9Q-D candidate | Disposition |
|---|---|
| 1–6. Oval, round, rectangular, square, heart and diamond labels | Created as `term-face-oval`, `term-face-round`, `term-face-rectangular`, `term-face-square`, `term-face-heart` and `term-face-diamond`. Descriptions carry only the referenced professional taxonomy’s bounded visible descriptors. |
| 7. Pear label | Created as `term-face-pear`; deliberately not mapped to a Module 2 value. |
| 8. Variation among category sets | Held as a separate general claim; no multi-taxonomy claim was added to the active records. |
| 9. Relative length/width | Included only as source-scoped descriptive words in term claims; no ratio or threshold. |
| 10–13. Forehead, cheek, jaw and chin descriptors | Included only where the cited term description actually names those visible characteristics. No individualized anatomy inference. |
| 14–18. Symmetry, landmarks and 2D/3D measurement claims | Held under unchanged K5-D11. No protocol, normality threshold or measurement-derived conclusion. |
| 19. Face-shape volume placement heuristic | Held; no universal hairstyle suitability was imported. |
| 20. Consultation factors | Created as `rule-face-assessment-context`, a qualified consultation heuristic that explicitly says a face label alone does not establish hairstyle or beard suitability. |
| 21. Beard outline example | Existing `rule-beard-volume-placement` retained unchanged; no growth, coverage or personal-suitability claim added. |

Also created `rule-grooming-beard-care-practical`. It gives general washing, combing and trimming guidance; it does not specify required coverage for a named style.

No new relationship records were justified by the sampled evidence. The active records are drafts with limited-support claims, explicit scope and limitations, and external evidence references. The evidence rows are preserved in the governed batch sidecar; they are not represented as canonical FFO source entities.

## Actual sources

| Evidence ID | Source and publisher | Locator and what it supports |
|---|---|---|
| `EV-R9E1B-UKY` | [Face Shape and Hair Care](https://publications.mgcafe.uky.edu/sites/publications.ca.uky.edu/files/fcs2847.pdf), University of Kentucky Cooperative Extension, FCS2-847 (June 2011) | pp. 2–3, “Face Shapes” and “Hairstylist Selection Advice.” Supports the seven terms’ limited descriptive vocabulary and consulting about individual characteristics, lifestyle and styling time. Its broad prescriptive face-shape advice and numeric ratio were not imported. |
| `EV-R9E1B-PROQUAL` | [ProQual Level 2 Diploma in Barbering](https://www.proqualab.com/wp-content/uploads/20230/9/ProQual-Level-2-Diploma-in-Barbering~1.pdf), ProQual (September 2023) | p. 25, “Consultation techniques” and “Factors.” Supports asking about client requirements, texture, length, density, growth patterns, face features and lifestyle. It does not establish a particular style’s suitability. |
| `EV-R9E1B-AAD` | [A dermatologist’s top tips for a healthy beard](https://www.aad.org/public/everyday-care/skin-care-secrets/face/healthy-beard), American Academy of Dermatology (updated 2021-12-14) | “How to care for facial hair” and “Dr. Rossi’s top tips for trimming your beard.” Supports general washing, combing and trimming guidance only; it does not establish style coverage or suitability. |

These source pages were accessed during the earlier R9Q-D/R9Q-B research and their supporting locators were reused. No new source pages were accessed in this pass. Hairstyle minimum-length/growth requirements and individualized color suitability remain unsupported by the evidence selected here.

## Eight practical scenarios

| Scenario | Actual customer information and knowledge | Authoritative-only versus development outcome | Result |
|---|---|---|---|
| 1. Low-maintenance office hairstyle | Office goal and low-maintenance preference. Existing R4B pilot consumed `term-hair-classic-pompadour`, `term-hair-classic-side-part`, `term-hair-brushed-up-undercut`, `term-hair-textured-quiff` and `rule-hairstyle-natural-side-part-placement`. | R4B pilot scores changed from `0.94/0.87/0.82/0.78` to `0.94/0.90/0.89/0.85`; the winner and order did not change. In the D2.3 pass, both corpora left maintenance `policy_blocked` because authorized candidates lack numeric required styling time. | **Partial.** Existing controlled signal is consumed; it does not establish low-maintenance customer suitability. |
| 2. Known length and growth direction | `hair_length_cm=4`, `hair_growth_direction=forward`; texture and density remain unknown. | D2.3 preserves both supplied values in `HairEvaluationInputBoundary`. Candidate length findings are `ineligible_knowledge`; growth findings are `policy_blocked`. Authoritative and development results are the same because there is no eligible candidate construction requirement. | **Partial.** Inputs are preserved; no real candidate constraint can be evaluated or ranked. |
| 3. Missing hairstyle appearance | Hair length, growth direction, texture and density are absent. | Both paths keep those fields missing. D2.3 reports `ineligible_knowledge`/`policy_blocked` dimensions and no customer-eligible candidate. No defaults are inferred. | **Demonstrated uncertainty handling.** |
| 4. Face terminology and uncertainty | Face query uses the descriptive label `round`; no measurement or personal suitability is requested. | Development resolver returns `term-face-round` and `rule-face-assessment-context`, with the limited UK Extension claim and evidence locator. Both are draft; `rankable=false`, `customer_eligible=false`, `explanation_eligible=false`. Authoritative baseline has no face result. | **Demonstrated retrieval; decision consumption blocked by design.** The information can support internal terminology/clarification, not a hairstyle or beard recommendation. |
| 5. Uneven beard coverage | `beard_coverage_pattern=patchy`; density, length and growth direction are unknown. | D2.4 preserves the confirmed coverage field. Its coverage feasibility remains `policy_blocked` and candidates are ineligible in both corpus modes. `rule-grooming-beard-care-practical` is retrievable for general information but is not consumed as a suitability constraint. | **Partial.** No personalized beard rank or growth prediction. |
| 6. Unknown beard coverage | Coverage, density, length and growth direction are missing. | D2.4 keeps them unknown and returns no eligible personal-style rank. The draft grooming-care rule does not fill those attributes. | **Demonstrated uncertainty handling.** |
| 7. Color coordination and explicit preference | Existing office wardrobe: navy shirt, beige chinos and brown loafers; then white T-shirt with the same bottom/footwear; then no declared color preference. D3/D5 uses `term-navy`, `term-beige`, `rule-color-relationships-and-combinations` and `preferences.explicit_style_preferences.preferred_colors`. | The R9E-0C matched outcomes were 75.5 in all three cases. Navy selects `look_3ca4d7338bc5ebfc`; white selects `look_3eefc36b755f019d` through the bounded D5 tie-break; no preference retains the deterministic navy look. No new color knowledge was added in this pass. | **Demonstrated existing coordination/preference path.** No complexion suitability inferred. |
| 8. Personal-color request without complexion evidence | Skin tone/undertone are missing or unconfirmed. | D2.5 leaves `skin_undertone` unknown. Authoritative and development paths do not create a suitability score or complexion-ranked result; face records do not alter the skin gate. | **Blocked by design.** General palette coordination remains separate. |

No sample accuracy percentage or manufactured ranking improvement is claimed. Retrieved knowledge is called “consumed” only where the previous R4B/D3/D5 traces showed actual evaluator influence. Face and grooming draft records are retrieval-only in these scenarios.

## Remaining work and boundaries

- Hairstyle: no new source-backed construction records were imported. Existing D2.3 tests show the gap: real candidates do not supply eligible minimum length, growth-direction, texture/density or numeric maintenance requirements. R4B remains a controlled draft pilot; customer activation is not justified.
- Beard: AAD care guidance is informational. Required coverage/length and growth-feasibility records remain held until specific professional evidence and eligible candidate contracts support them. D7 remains informational-only for unsupported personal suitability.
- Color: general coordination and explicit preferences already work. No new personal-complexion guidance was added. Undertone and complexion suitability remain conditional/unknown without trustworthy user evidence and eligible rules.
- Face: no face-specific evaluator consumes the newly retrieved descriptive items. Existing suitability and measurement gates remain closed; K5-D11 is unchanged.
- Module 2 still distinguishes hair curl pattern, strand texture and density; this pass did not infer or merge those values.

## Files changed

- `DECISIONS.md` — DEC-054 founder scope and implementation note.
- `backend/app/data/ffo/schemas/face.schema.json`, `backend/app/data/ffo/__init__.py` — strict descriptive face term schema registration.
- `backend/app/data/ffo/excel_import.py`, `backend/app/data/ffo/staging_governance.py` — face term/rule mapping and exact development create shapes.
- `backend/app/domain/services/knowledge_resolver.py` — bounded `face` domain retrieval and characteristic field exposure.
- `backend/scripts/dev_knowledge.py`, `dev_knowledge/registry.json`, and new archive copies — base-manifest metadata rebind and active batch registry.
- `backend/tests/test_ffo_excel_import.py`, `backend/tests/test_knowledge_resolver.py` — face import and retrieval assertions.
- `docs/validation/knowledge_expansion/ke2/KE2_field_dictionary.csv`, `docs/validation/knowledge_expansion/ke4/KE4_0_field_mapping_resolution.csv` — representation mapping.
- `docs/validation/knowledge_expansion/ke5/batch03/` — workbook, claims, exact scope and allocations used for ingestion.
- `CURRENT_STATE.md` and this report.

## Verification

The active corpus was resolved from the archive-backed development registry. The final check verified all 28 archives and byte-level record parity for all 23 metadata-rebound batches against their preserved original archives. It found 489 base, 595 active overlay, and 1,011 merged/indexed records; all nine expected face/grooming records and their limited claims were present in the active corpus. `customer_boundary()` passed and all active overlay records remain draft.

The consolidated affected suite completed with **129 passed and 3 failed**. Each failure was a stale test expectation for the intentional schema digest or the nine added active records: `test_legacy_parity_owner_isolation_and_dormant_gates`, `test_overlay_resolves_expanded_knowledge_without_customer_eligibility`, and `test_fashion_consumption_pilot_uses_shared_evaluators_and_stays_isolated`. After updating only those expected constants, the three exact tests passed (**3 passed**). The consolidated suite was not rerun. Pytest emitted its existing non-fatal Windows cache permission warning.

No production activation, commit or push was performed.
