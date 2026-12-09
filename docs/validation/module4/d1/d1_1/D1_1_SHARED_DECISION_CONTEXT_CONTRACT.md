# D1.1 — Shared Typed DecisionContext Contract

**Status:** Implemented (D1.1 only; no consumer migration, no D1.2 resolution, no behavior change)
**Module:** `backend/app/domain/services/decision_context.py`
**Branch:** `module4-decision-engine` (based on `checkpoint-d0-kp6`, `20b433cc23fe2ddf8e533a695e1e9e572cef11d9`)

---

## 1. Architecture & Boundary

`DecisionContext` in `backend/app/domain/services/decision_context.py` is the shared, pure-domain (BA-3), deeply immutable Stage-1 snapshot of decision inputs for Module 4.

- **Pure domain:** No FastAPI, no SQLAlchemy, no HTTP, no environment reads, and no external I/O during construction.
- **Snapshot semantics:** Represents an immutable point-in-time snapshot assembled from existing Module 2 User Model contracts, request-scoped context, and Module 3 knowledge version metadata.
- **Not a replacement:** Does not replace Module 2 User Model storage/contracts, does not create a second persistent `StyleProfile`, does not infer personal attributes, and does not perform D1.2 precedence resolution or D1.3 knowledge retrieval.
- **Deep immutability:** All dataclasses are `@dataclass(frozen=True)`. Nested mappings are recursively wrapped in `types.MappingProxyType`, lists become `tuple`, sets become `frozenset`, and `FacialAttributeEvidence` instances are frozen via `dataclasses.replace` so neither caller input mutation nor nested attribute mutation can alter a constructed `DecisionContext`.

---

## 2. Type Contracts

| Contract | Role | Key Fields / Invariants |
|---|---|---|
| `OwnerScope` | Owner & session isolation | `is_authenticated`, `owner_id`, `session_id`, `request_id`. Enforces: guest cannot carry `owner_id`; authenticated requires non-empty `owner_id`. |
| `FaceProfileSnapshot` | Subject 1 (Face) | `face_shape` (normalized via `normalize_facial_shape`), G1 descriptors (`forehead_height_category`, `jawline_shape`, `chin_shape`, `cheekbone_prominence`, `hairline_boundary_shape`), `facial_profile_subjects` (frozen mapping). |
| `HairProfileSnapshot` | Subject 1 (Hair) | M1 (`hair_type`, `hair_density`), E2A (`hair_texture`, `hair_length_category`, `hair_color`, `hairline_boundary_shape`, `current_hairstyle_id`), G2 (`hair_length_cm`, `hair_coverage_pattern`, `hair_growth_direction`, `cowlick_present`). |
| `BeardGroomingSnapshot` | Subject 1 (Beard & grooming) | `beard_present` (`False` vs `None` preserved), `current_beard_style_id`, `beard_density`, `beard_length_category`, `beard_length_cm`, `beard_color`, `beard_coverage_pattern`, `beard_growth_direction`. |
| `SkinProfileSnapshot` | Subject 1 (Skin) | `skin_tone`, `skin_undertone`, G3 (`skin_surface_appearance`, `skin_visible_texture`, `skin_tone_evenness`). |
| `BodyProfileSnapshot` | Subject 1 (Body) | `body_type`, `body_shape`, E3A/G3 measurements (`height_cm`, `shoulder_width_cm`, `chest_circumference_cm`, `waist_circumference_cm`, `hip_circumference_cm`, `neck_circumference_cm`, `upper_arm_circumference_cm`, `thigh_circumference_cm`, `inseam_cm`, `arm_length_cm`, `torso_length_cm`), G3 proportions (`torso_leg_proportion`, `shoulder_slope`, `usual_posture_appearance`), `body_proportions` (derived ratios via `skin_body_profile.body_proportions()`). |
| `AppearanceSnapshot` | Subject 1 aggregate | `display_name`, `style_type`, `source_run_id`, `face`, `hair`, `beard`, `skin`, `body`, `legacy_appearance` (`AppearanceProfile`), `completeness` (`None` unless supplied/computed). |
| `StructuredGoalSnapshot` & `GoalsSnapshot` | Subject 2 (Goals) | `appearance_goals` + `structured_goals` (`tuple[StructuredGoalSnapshot, ...] | None`, including G4 `desired_changes`, `preserve_characteristics`, `acceptable_tradeoffs`). |
| `PreferencesSnapshot` | Subject 3 (Preferences) | Reuses `ExplicitStylePreferences` (6 E5A groups, `None` vs `()` preserved), G4 groups (`preferred_patterns`, `disliked_patterns`, `preferred_garment_categories`, `excluded_garment_categories`), `style_type`, `preferred_fits`, `preferred_occasions`, `excluded_look_ids`, `preferred_look_ids`, `dislikes_note`, `appearance_boundaries`. |
| `PersistentLifestyleContext` | Subject 4 (Durable) | Reuses `OwnerContext` (E6A/E6B, valid `0` preserved), `maintenance_preference`, `practical_restrictions`, `clothing_sizes`, `wardrobe_item_ids`, `wardrobe_item_count`. |
| `RequestContext` | Subject 4 (Temporary) | `occasion`, `activity`, `weather` (reuses `WeatherContext`), `weather_freshness_timestamp`, `dated_event_type/date/time`, `request_budget_cap`, `request_budget_currency`, `dress_requirement_override`, `request_timestamp`. |
| `AttributeEvidenceSnapshot` & `EvidenceSnapshot` | Subject 5 (Evidence) | `attribute_evidence` (frozen mapping of key → `AttributeEvidenceSnapshot`), `explicit_corrections`, `face_shape_evidence`, `hair_beard_observations`, `skin_body_observations`. Unknown `confidence` stays `None`. |
| `HistoryAndLearningSnapshot` | Subjects 6 & 7 | `attribute_history_enabled` (default `False`; forces `attribute_history_records=None` when `False`), `saved_look_ids`, `favorite_product_ids`, `feedback_signals`, `learning_controls` (reuses `LearningControls`), `style_profile_version`. |
| `KnowledgeMetadataSnapshot` | Module 3 metadata | `catalog_knowledge_version`, `ffo_version` (`FFO_VERSION`), `corpus_digest`, `published_only_enforced`, `customer_guidance_eligible`, `receipt_verified`. Enforces fail-closed invariant: cannot set `customer_guidance_eligible=True` or `published_only_enforced=False` without `receipt_verified=True`. |
| `DecisionContext` | Root Stage-1 snapshot | Composes all 9 snapshots above; provides `.guest()`, `.from_user_state(...)`, `.from_legacy_context(...)`, `.to_hairstyle_context()`, `.to_grooming_context()`. |

---

## 3. Architecture Decisions Introduced in D1.1

1. **Dedicated module `backend/app/domain/services/decision_context.py`:** Rather than breaking existing positional constructors of `analysis_rules.DecisionContext` and `grooming_rules.DecisionContext`, the shared contract lives in `decision_context.py` with explicit bidirectional compatibility adapters (`from_legacy_context`, `to_hairstyle_context`, `to_grooming_context`).
2. **Composition over duplication:** Existing frozen domain contracts (`OwnerContext`, `ExplicitStylePreferences`, `AppearanceProfile`, `WeatherContext`, `LearningControls`, `FacialAttributeEvidence`, `HairBeardObservations`, `SkinBodyObservations`) are composed directly rather than duplicated.
3. **Recursive immutability at construction:** Nested dicts/lists/sets in `facial_profile_subjects`, `attribute_evidence`, `clothing_sizes`, `feedback_signals`, and `FacialAttributeEvidence.raw_measurements` are frozen in `__post_init__` / factory assembly.
4. **Fail-closed history & knowledge guards:** `HistoryAndLearningSnapshot` strips `attribute_history_records` whenever `attribute_history_enabled=False`; `KnowledgeMetadataSnapshot` rejects `customer_guidance_eligible=True` or `published_only_enforced=False` when `receipt_verified=False`.
