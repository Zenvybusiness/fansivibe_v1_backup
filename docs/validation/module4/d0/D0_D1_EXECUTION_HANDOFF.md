# D0 — D1 Execution Handoff

**Status:** Read-only investigation output. No code changes.
**Purpose:** Exact recommended next D1 scope (first smallest safe execution package). Do not execute.

---

## Recommended first package: D1.1 — Shared typed DecisionContext

### Why D1 first

D1 (Information resolution) is the foundation of the eight-stage pipeline. Every later stage (candidates, filter, score, rank, explain, recommend, feedback) reads from `DecisionContext`. Currently no shared typed context exists — each task assembles its own context inconsistently. D1 is the smallest safe change that unifies context resolution without changing any decision behavior.

### Exact scope (D1.1 only)

**Implement:** A single shared typed `DecisionContext` dataclass covering:
- All seven User Model subjects (identity, goals, preferences, lifestyle, evidence, history, learning)
- Appearance profile (face, hair, beard, skin, body)
- Knowledge snapshot reference (version, canonical IDs)
- Guest vs authenticated context separation

**Do not implement (deferred to later packages):**
- Pipeline orchestrator (`Pipeline` class)
- Config-driven business rules (`business_rules.py`)
- D2–D8 stage implementations
- Any scoring, filtering, or ranking changes
- Any production activation

### Existing code to reuse (no changes needed)

| Component | File | What it provides |
|---|---|---|
| `DecisionContext` | `backend/app/domain/services/analysis_rules.py:183` | appearance, preferences, completeness, knowledge_version (hair/grooming only) |
| `OwnerContext.from_preferences()` | `backend/app/domain/owner_context.py:25` | dailyRoutine, workEnvironment, regularActivities, comfortRequirements, dressRequirements, lifestyleNote, min/maxBudget, budgetCurrency, dailyStylingMinutes, weeklyMaintenanceMinutes |
| `ExplicitStylePreferences.from_preferences()` | `backend/app/domain/style_preferences.py:54` | preferredAesthetics, dislikedAesthetics, preferredColors, dislikedColors, preferredMaterials, excludedMaterials, preferredPatterns, dislikedPatterns, preferredGarmentCategories, excludedGarmentCategories |
| `AppearanceProfile` | `backend/app/domain/value_objects.py:72` | faceShape, skinTone, bodyType, styleType, sourceRunId, evidence/observations |
| `CatalogKnowledgeSource.knowledge_version` | `backend/app/data/catalog.py:115` | "1.1" (catalog content version) |

### Files likely affected

| File | Change |
|---|---|
| `backend/app/domain/services/analysis_rules.py` | Expand `DecisionContext` to cover all seven User Model subjects + appearance + knowledge version; keep existing fields for backward compatibility |
| `backend/tests/test_decision_context.py` | New unit tests for context assembly |

No other files change. No production code behavior changes.

### Required tests

1. Missing preference group → `None` (neutral), not empty tuple
2. Explicitly cleared group → empty tuple, no legacy fallback
3. Unknown attribute → absent, not defaulted
4. Guest context → no repository access (request/local values only)
5. Identical inputs → identical `DecisionContext` (deterministic)
6. Face shape absent → completeness < 1.0, no defaulting

### Acceptance criteria

- Single `DecisionContext` type exists and is importable by all stages
- All seven User Model subjects resolvable from User Model repositories
- Explicit clear = empty, not fallback to legacy
- Unknown = absent, never defaulted
- Guest context request/local only, no repository queries
- Backward compatible: existing hairstyle/grooming pipelines continue to work unchanged

### Production restrictions

- No schema changes
- No production trust material
- No knowledge publication
- No customer guidance activation
- Customer eligibility disabled throughout
- No behavior change to existing decision paths

### Handoff to Module 4 owner

This package is ready for implementation once the shared checkpoint commit is created and both founders have access to the same reviewed baseline (see `KP6_GIT_BASELINE_AND_COORDINATION_GUIDE.md`). Do not begin implementation before branching.
