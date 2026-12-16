# D2.7 — Shared Context and Candidate Binding Contract

## 1. Shared Owner, Snapshot, and Trace Consistency (`verify_shared_context_consistency`)

Every domain input (`CombinedDecisionInput`) and any optional `precomputed_face_result` supplied to `build_combined_appearance_input` must originate from the exact same resolved personal context:

1. **Owner Isolation (`OwnerIsolationError`):** `other_ctx.owner == base_ctx.owner` (checks `owner_id`, `is_authenticated`, and `scope_type`). Cross-owner and guest-vs-authenticated combinations raise `OwnerIsolationError`.
2. **Snapshot Equivalence (`CombinedAppearanceContextError`):** `other_ctx == base_ctx` (verifies `appearance`, `goals`, `preferences`, `lifestyle`, `request`, `evidence`, `history_learning`, and `knowledge` — equal `owner_id` alone is never treated as proof of equivalence).
3. **Trace Equivalence (`CombinedAppearanceContextError`):** `other_trace == base_trace` (verifies `ResolutionTrace` fields, explicit corrections, explicit clears, and request traces).
4. **Precomputed Facial Result Binding:** `precomputed_face_result.facial_input` must equal `build_facial_evaluation_input(build_appearance_input_boundary(base_ctx), base_trace)` and match the requested `FacialRelationshipQuery` tuple `(relationship_category, rule_id, candidate_id, target_facial_attribute)` before reuse.
5. **Task-Request Trace Reisolation:** When invoked with `SharedDecisionSession`, `evaluate_combined_appearance_internal` calls `session.for_task_request(request_context, evaluation_time=evaluation_time)`, preserving D1.5's immutable base snapshot and fresh `request.*` trace isolation.

## 2. Candidate Identity and Relationship Binding

- Distinct candidate identities are preserved per domain (`hairstyle_candidate_ids`, `beard_candidate_ids`, `color_queries`, `garment_queries`, `hair_beard_queries`).
- Cross-domain relationships bind explicitly to `(source_candidate_id, target_candidate_id)` and `relationship_id`.
- A facial relationship evaluation is never transferred across different hairstyle or beard candidates by family similarity, and missing relationship endpoints are never guessed or minted.
- Optional/unrequested domains remain `not_evaluated` (`unrequested_dimensions`) and are never treated as rejected candidates.
