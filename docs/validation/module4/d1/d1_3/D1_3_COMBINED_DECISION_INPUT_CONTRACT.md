# D1.3 — Combined Decision Input Contract

## Contract: `CombinedDecisionInput`

Defined in `backend/app/domain/services/knowledge_resolver.py` and constructed by `KnowledgeResolver.build_combined_input(context_result, knowledge_result)` or `app.application.knowledge_resolution.resolve_domain_knowledge(...)`.

### Fields
- `context_result: ContextBuildResult` — immutable Stage-1 `DecisionContext` + original `ResolutionTrace` (personal observations, preferences, goals, lifestyle, E7C signals).
- `knowledge_result: KnowledgeResolutionResult` — immutable resolved knowledge items, bounded attributes, rule/relationship/claim references, eligibility outcomes, and `KnowledgeResolutionTraceEntry` tuple.
- `decision_task: str`
- `unresolved_policies: tuple[str, ...]` — preserved from `context_result.trace.unresolved_policies`.
- `missing_information: tuple[str, ...]` — unknown user attributes + unresolved knowledge queries.
- `limitations: tuple[str, ...]` — deduplicated personal + knowledge limitations.

### Separation Invariants
- Personal evidence and fashion knowledge evidence are never merged into a single confidence score.
- User observations are never written into the FFO corpus or treated as reusable fashion knowledge.
- `DecisionContext` and `ResolutionTrace` are preserved identically without mutation.
- `KnowledgeResolutionTraceEntry.consumed_by_evaluator` is `False` throughout D1.3.
