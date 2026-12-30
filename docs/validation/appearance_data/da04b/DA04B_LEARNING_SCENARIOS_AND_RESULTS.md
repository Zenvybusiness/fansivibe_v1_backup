# DA-04B Learning Scenarios and Results

The scenarios below reuse existing synthetic unit/API fixtures; they introduce no real customer data. “Passed” refers only to the named non-database focused checks run for this DA task. PostgreSQL cases are marked separately because the required isolated verification database was unavailable.

| # | Synthetic scenario | Result / evidence |
|---:|---|---|
| 1 | New customer with no supplied preference or behavior | Unknown stays unknown; no behavioral influence in the empty-signal path. D4.5 counterfactual baseline passed. |
| 2 | Customer explicitly selects canonical color/material/aesthetic values | Catalog validation, sparse update, clear semantics and contradiction rejection passed in `test_style_preferences.py`. Persistence-to-consumer PostgreSQL test exists but was blocked this run. |
| 3 | Customer repeatedly saves distinct products with the same canonical attribute | Existing E7B path can surface an owner-scoped suggestion after its documented 3-target/90-day requirement; acceptance is manual. PostgreSQL lifecycle test exists but was blocked this run. |
| 4 | Customer receives one impression/click without feedback | Remains exposure-only; no positive or negative preference evidence. D4.5 synthetic evaluation passed. |
| 5 | Customer rejects a candidate and supplies a reason | Feedback contract stores rating and reason. Existing evidence evaluation consumes the rating; the free-text reason is not projected/interpreted. No reason-based preference claim. D4.5 synthetic evaluation passed. |
| 6 | Customer rejects a candidate without a reason | Rating remains explicit feedback; missing reason stays absent. No additional claim is inferred. D4.5 passed. |
| 7 | Customer corrects profile information | Profile update paths preserve owner-authored state and correction provenance; canonical preference correction/transition checks passed. PostgreSQL appearance-correction lifecycle was not run. |
| 8 | Inferred favorite signal conflicts with an explicit dislike/exclusion | Conflict is surfaced; explicit dislike, exclusion and cleared values remain protected. D4.5 passed. |
| 9 | Customer changes or clears a preference | Owner edit supersedes the selected group, records removals/corrections and preserves unrelated profile values. Style preference unit checks passed. |
| 10 | Customer repeatedly wears an owned wardrobe group | Wear evidence remains observational and is not converted into approval of every item. D4.5 passed. |
| 11 | Same discovery event or feedback request is replayed | Discovery idempotent replay and feedback concurrent replay checks passed; same key with conflicting feedback payload returns conflict. |
| 12 | Evidence arrives out of order, is undated, or falls outside the learning cutoff | Timestamp-bound validation and cutoff logic exclude undated or at/before-cutoff evidence. Unit checks passed; SQL E7C replay lifecycle was blocked. |
| 13 | No feedback exists for a candidate | No feedback evidence is created; no behavior-based preference effect. D4.5 baseline passed. |
| 14 | Another customer's event/feedback is supplied to the evaluator | Owner mismatch fails closed; guest scope cannot consume persisted owner evidence. Synthetic owner-isolation checks passed. |
| 15 | Customer disables/reset learning or deletes their account | Unit tests confirm disabled learning blocks signals while preserving explicit preferences; discovery account-deletion cascade passed. SQL learning-control lifecycle was blocked; reset advances evidence cutoff rather than deleting stored events. |

## Execution record

Focused command selection: behavioral learning/feedback, behavioral evidence, explicit style preferences, outcome learning, and selected discovery identity/idempotency/deletion cases. Result: **37 passed, 4 skipped**. Four PostgreSQL User Model verification selections were then attempted with the prescribed `tests.verification.guard_0041`; the guard could not start because local database `fansivibe_module2_verify_0041` does not exist. No database was created and no schema or data was changed.
