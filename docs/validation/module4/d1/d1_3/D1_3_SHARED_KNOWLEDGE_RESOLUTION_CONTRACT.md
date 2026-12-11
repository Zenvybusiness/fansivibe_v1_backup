# D1.3 — Shared Knowledge Resolution Contract

**Status:** Implemented (D1.3 only; no D1.4 consumer migration, no evaluator/scoring/ranking changes)
**Domain Module:** `backend/app/domain/services/knowledge_resolver.py`
**Application Composition:** `backend/app/application/knowledge_resolution.py`
**Branch:** `module4-decision-engine` (based on `checkpoint-d0-kp6`, `20b433cc23fe2ddf8e533a695e1e9e572cef11d9`)

---

## 1. Architecture & Ownership Boundaries

- **Pure-Domain Resolution (`KnowledgeResolver`):** Resides in `backend/app/domain/services/knowledge_resolver.py`. Pure Python (BA-3): no FastAPI, no SQLAlchemy, no HTTP, no DB/file I/O, no environment reads, no hidden wall-clock calls, and no imports from `app.application` or `app.infrastructure`. Accepts pre-built `corpus_index`, optional `KnowledgeSource` port, `ContextBuildResult` / `DecisionContext`, `KnowledgeQuery` sequence, optional `TrustedKnowledgeAuthorization`, `snapshot_digest`, and `evaluation_time`.
- **Application Composition (`resolve_domain_knowledge`):** Resides in `backend/app/application/knowledge_resolution.py`. Loads/supplies corpus documents, invokes `app.application.knowledge_gates.resolve_verified_domain_gate`, supplies `CatalogKnowledgeSource` via `KnowledgeSource`, and delegates to `KnowledgeResolver.resolve` + `KnowledgeResolver.build_combined_input`.
- **Module 3 vs Module 4 Boundary:** Module 4 consumes existing canonical identities, schemas, and `app.data.ffo.*` access contracts without minting new identities, modifying authoritative documents, or building a second knowledge repository.

---

## 2. Inputs & Outputs

- **Inputs:**
  - `context_or_result: DecisionContext | ContextBuildResult` (read-only; never mutated)
  - `decision_task: str`
  - `queries: Sequence[KnowledgeQuery]` (explicit bounded queries by `domain`, `concept`, `catalog_code`, `entity_kind`, `rule_id`, `subject`, `usage_purpose`)
  - `corpus_index: Mapping[str, Any]`
  - `operational_source: KnowledgeSource | None`
  - `authorization: TrustedKnowledgeAuthorization | None` (fail-closed by default)
  - `snapshot_digest: str | None`, `evaluation_time: datetime | None`
- **Outputs:**
  - `KnowledgeResolutionResult` (deeply immutable via `@dataclass(frozen=True)` and `_freeze_value`): `decision_task`, `domain`, `usage_purpose`, `ffo_version`, `catalog_knowledge_version`, `snapshot_digest`, `items: tuple[ResolvedKnowledgeItem, ...]`, `trace: tuple[KnowledgeResolutionTraceEntry, ...]`, `metadata_warnings`, `limitations`.
  - `CombinedDecisionInput`: pairs `ContextBuildResult` and `KnowledgeResolutionResult` without merging personal evidence with fashion evidence.
