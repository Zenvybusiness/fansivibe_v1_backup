# D1.5 Final Shared Architecture

## 1. Pure-Domain Foundation (`backend/app/domain/services/`)

- `decision_context.py`: Immutable `DecisionContext` (`OwnerScope`, `AppearanceSnapshot`, `GoalsSnapshot`, `PreferencesSnapshot`, `PersistentLifestyleContext`, `RequestContext`, `EvidenceSnapshot`, `HistoryAndLearningSnapshot`, `KnowledgeMetadataSnapshot`) + legacy bidirectional adapters.
- `context_builder.py`: `ContextBuilder` (`build`, `build_context`, `resolve_request_context`), `ContextBuildResult`, `ResolutionTrace`, `FieldResolutionTrace`, `SignalResolutionOutcome`, `OwnerIsolationError`.
- `knowledge_resolver.py`: `KnowledgeResolver` (`resolve`, `build_combined_input`), `KnowledgeQuery`, `TrustedKnowledgeAuthorization`, `issue_verified_authorization`, `KnowledgeResolutionResult`, `CombinedDecisionInput`.
- Pure-domain consumers: `hairstyle_consumer.py`, `grooming_consumer.py`, `outfit_consumer.py`, `product_consumer.py`, `complete_looks_consumer.py`, `look_feed_consumer.py`.

## 2. Internal Application Composition (`backend/app/application/`)

- `knowledge_resolution.py`: `resolve_domain_knowledge` wiring `resolve_verified_domain_gate`, `CatalogKnowledgeSource`, and FFO corpus index.
- Internal/test-only consumer compositions: `hairstyle_consumer.py`, `grooming_consumer.py`, `outfit_consumer.py`, `product_consumer.py`, `complete_looks_consumer.py`, `look_feed_consumer.py`.
- `decision_composition.py`: `SharedDecisionSession`, `build_shared_decision_session`, `evaluate_outfit_with_provenance` (`EXPLICIT_ITEM_ID_PROVENANCES`), `evaluate_home_today_look_internal`, `build_ai_stylist_context_summary`, deterministic tool adapters (`recommend_hairstyle_cards_internal`, `recommend_grooming_cards_internal`, `recommend_outfit_cards_internal`), and `CrossFeatureTraceRecord` (`summarize_consumer_trace`).

## 3. Architectural Boundary Verification (AST-Checked)

- Static AST import verification across all 9 `backend/app/domain/services/` D1 files confirmed **0** imports of `fastapi`, `sqlalchemy`, `app.application`, `app.infrastructure`, `app.api`, or `app.ai`.
- User Model remains authoritative personal source; FFO remains authoritative structured fashion knowledge source; operational catalogs remain distinct; no new database tables or migrations (`0042` baseline intact); no customer endpoints activated.
