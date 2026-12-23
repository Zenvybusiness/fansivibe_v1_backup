"""Repository ports — persistence seams the application layer depends on.

Implementations live in `app/infrastructure/db/repositories.py`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time
from typing import TYPE_CHECKING, Callable, Any, Literal, Optional, Protocol, Sequence, runtime_checkable
from uuid import UUID

if TYPE_CHECKING:
    from app.domain.attribute_history import (
        AttributeEventKind, AttributeHistoryEvent, AttributeHistoryEvidence,
        AttributeHistoryOperation, AttributeHistoryRecord,
    )
    from app.domain.facial_profile import FacialAttributeEvidence
    from app.domain.services.media_attention import (
        ContributingRecordAssignment,
        MediaAttentionEvidence,
        MediaAttentionObservation,
    )
    from app.domain.services.normalization import NormalizedProduct
    from app.domain.services.product_identity import IdentityDecision
    from app.domain.services.search_interest import SearchInterestObservation
    from app.domain.services.trends import ObservationEvidence


@dataclass(frozen=True)
class AnalysisRunRecord:
    """A bare `analysis_runs` row (owner-scoped read).

    ``knowledge_version`` is the combined knowledge provenance (STEP 12.3,
    ``<catalog>+<OI>``); ``None`` marks a legacy row — unknown, never inferred.
    """

    id: UUID
    run_type: str
    status: str
    engine_version: str
    created_at: datetime
    completed_at: Optional[datetime]
    input_media: Optional[dict]
    result: Optional[dict]
    error: Optional[dict]
    knowledge_version: Optional[str] = None
    idempotency_key: Optional[str] = None


@dataclass(frozen=True)
class AnalysisRunSummary:
    """A list-row summary (no `result`, no `error`)."""

    id: UUID
    run_type: str
    status: str
    engine_version: str
    created_at: datetime
    completed_at: Optional[datetime]
    input_media: Optional[dict]
    knowledge_version: Optional[str] = None


@dataclass(frozen=True)
class SavedLookRecord:
    """A `saved_looks` row (owner-scoped read).

    ``source_context`` is the backend-owned domain discriminator (STEP 11.16:
    hairstyle/grooming/outfit, plus M9 "daily" via 0018). It defaults to
    ``None``, which marks a legacy row written before the contract — domain
    unknown, never inferred.
    """

    id: UUID
    look_id: Optional[str]
    title: str
    snapshot: dict
    source_run_id: Optional[UUID]
    created_at: datetime
    source_context: Optional[str] = None


@dataclass(frozen=True)
class UserEventRecord:
    """A `user_events` row (owner-scoped read, M8-A).

    `event_type` is the stable `event_types` code (K9.1, never a label).
    `event_time` is wall-clock `HH:mm` with no timezone (DEC-016);
    `None` means no time was supplied. `location`/`notes` are verbatim
    stored text (`None` = absent); no trimming or normalization is ever
    applied at this layer.
    """

    id: UUID
    user_id: UUID
    title: str
    event_type: str
    event_date: date
    event_time: Optional[time]
    location: Optional[str]
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class EventOutfitComponent:
    """One owned wardrobe item inside an event outfit (M8-C).

    Honest subset of the ensemble `OutfitComponent`: `id` is the real
    backend wardrobe UUID string; `category`/`color`/`material` are the
    stored vocab codes (K9.1, labels never on wire — M9 C12 precedent).
    `colorHex` has no server source and is absent by construction
    (DEC-015, AI-0). `reason` states only the grounded selection fact
    (the item's slot pick for the derivation occasion) — never comfort,
    fit, mood, or AI claims.
    """

    id: str
    name: str
    category: str
    color: str
    material: Optional[str]
    reason: str


@dataclass(frozen=True)
class EventOutfitRecommendation:
    """A derived event outfit (M8-C, UC-21) — read/derive only.

    Honest subset of the ensemble `OutfitRecommendation`: `match_score`
    is the winner's 0–100 budget score rescaled to the family 0..1
    wire scale; `selected_occasion` is the event TYPE CODE. Fields with
    no engine source (`colorHarmony`, `bodyFit`, `occasionMatch`,
    `styleScoreImpact`, `improvementSuggestion`, `selectedMood`,
    `selectedColorPalette`, per-component `colorHex`) are absent by
    construction (AI-0 honesty outranks DTO-completeness — DEC-015,
    M5 P-3 precedent). The canonical DTO carries no alternatives
    (verified: DAILY §4.4, V1, builder mock), so runners-up are never
    exposed here.
    """

    title: str
    match_score: float
    components: list["EventOutfitComponent"]
    reasons: list[str]
    selected_occasion: str


@dataclass(frozen=True)
class TodayLookComponent:
    """One owned wardrobe item inside a derived TodayLook (M9, UC-16/UC-17).

    Honest subset of the derived-look `DailyOutfitComponent`:
    `id`/`name` come from the owned row; `category`/`color`/`material`
    are the stored vocab codes (K9.1, labels never on wire — DEC-018
    C12). `colorHex` has no server source and is absent by construction
    (AI-0, same verified fact as DEC-015).
    """

    id: str
    name: str
    category: str
    color: str
    material: Optional[str]
    image_url: Optional[str] = None


@dataclass(frozen=True)
class TodayLookAlternative:
    """One ranked runner-up surfaced with a TodayLook (M9, DEC-018 C12).

    Minimal mapping only: a stable id derived from the alternative's own
    member wardrobe UUIDs (never mock ids) plus the candidate's native
    0–100 score. Names and style labels have no grounded source and are
    absent by construction (AI-0).
    """

    id: str
    match_score: int


@dataclass(frozen=True)
class TodayLookRecommendation:
    """A derived TodayLook (M9, UC-16/UC-17) — read/derive only.

    The derived-look family DTO (DAILY §4.4): `match_score`/`style_score`
    are the winner's native 0–100 int scale (STEP-13 budget, no rescale —
    DEC-018 C12); `occasion` is the seeding event TYPE CODE when
    event-seeded, else the preferred-occasion derivation (`None` when
    neither exists — omitted, never fabricated); `selected_item_ids` is
    the canonical sorted-unique winner UUID list (the additive top-level
    field that reuses M7 validation verbatim); `alternatives` are
    `ranked[1:3]`; `style_dna` carries only present profile subfields;
    `total_items`/`matching_items` are grounded wardrobe counts.
    `weather` has no provider in v1 and stays `None` (absent hint,
    never an error — DEC-017-G). Sourceless optionals (`aiInsights`,
    `dailyStyleTip`, `aiSelectionReason`, `confidenceBoost`,
    `wardrobeContext.insight`) are absent by construction (AI-0).
    """

    title: str
    occasion: Optional[str]
    description: str
    match_score: int
    style_score: int
    components: list["TodayLookComponent"]
    reasons: list[str]
    style_dna: Optional[dict]
    total_items: int
    matching_items: int
    alternatives: list["TodayLookAlternative"]
    selected_item_ids: list[str]
    weather: Optional[dict[str, Any]] = None
    recommendation_id: str = ""
    source_type: str = "wardrobe_derived"
    selected_vibe: Optional[str] = None
    is_personalized: bool = True
    image_url: Optional[str] = None


@dataclass(frozen=True)
class OutfitComponent:
    """One owned wardrobe item inside a derived outfit (M13, UC-28/UC-29).

    Ensemble-family `OutfitComponent`: `id`/`name` come from the owned
    row; `category`/`color`/`material` are the stored vocab codes;
    `reason` states only the grounded slot-pick fact (M8-C precedent).
    `colorHex` has no server source and is absent by construction
    (AI-0, same verified fact as DEC-015/M9).
    """

    id: str
    name: str
    category: str
    color: str
    material: Optional[str]
    reason: str


@dataclass(frozen=True)
class OutfitRecommendation:
    """A derived outfit (M13, UC-28/UC-29) — read/derive only.

    The ensemble-family DTO (REC_API §4.3, V1 §6.7): `match_score` is
    the winner's 0–100 budget score rescaled to the family 0..1 wire
    scale (M8-C precedent, no second scoring); `selected_occasion`/
    `selected_mood`/`selected_color_palette` echo the validated request
    prefs (stripped, else verbatim). Metric prose (`color_harmony`, `body_fit`,
    `occasion_match`, `style_score_impact`, `improvement_suggestion`)
    states only request/composition/score facts (palette + member
    colors + counts, requested fit, occasion + coverage, ensemble
    match percent, coverage gaps) — never engine-signal claims, comfort
    or flattery prose (AI-0). No alternatives: the canonical DTO
    carries none, so runners-up are never exposed here.
    """

    title: str
    match_score: float
    components: list["OutfitComponent"]
    reasons: list[str]
    color_harmony: str
    body_fit: str
    occasion_match: str
    style_score_impact: str
    improvement_suggestion: str
    selected_occasion: str
    selected_mood: str
    selected_color_palette: str
    occasion_explanation: Optional[dict] = None
    ranking_points: Optional[float] = field(default=None, compare=False)


@dataclass(frozen=True)
class WardrobeItemRecord:
    """A `wardrobe_items` row (owner-scoped read)."""

    id: UUID
    user_id: UUID
    name: str
    category: str
    color: str
    material: Optional[str]
    is_favorite: bool
    image_ref: Optional[dict[str, Any]]
    created_at: datetime
    updated_at: datetime
    # STEP 2.9 (C-02-F Option B): persisted fit evidence; trailing defaults
    # keep every existing construction valid (absent = None = neutral).
    fit: Optional[str] = None
    fit_confidence: Optional[float] = None
    # WD-CLOSE-02A-R1: trailing defaults keep every existing construction valid.
    attributes: Optional[dict[str, Any]] = None
    secondary_categories: Optional[list[str]] = None


@dataclass(frozen=True)
class WardrobeInsightSummary:
    """Aggregate wardrobe facts for one owner (W-7/UC-14 input).

    `counts_by_category` covers every active `wardrobe_categories` code in
    code order (zero where the owner has no items); `total` and
    `favorite_count` are owner-scoped. Pure facts — prose is composed in
    the application layer.
    """

    total: int
    favorite_count: int
    counts_by_category: dict[str, int]


@dataclass(frozen=True)
class SavedLookCoverage:
    """Deterministic saved-outfit coverage facts for one owner (W-7/UC-14 input).

    `saved_outfit_count` is the owner's `source_context == "outfit"` save
    count — hairstyle/grooming/legacy rows never count, because only outfit
    saves can reference wardrobe items (`snapshot.selectedItemIds`).
    `represented_item_ids` are the distinct canonical wardrobe UUID strings
    from those saves that still resolve to the owner's current wardrobe
    items (stale/deleted IDs dropped). `represented_categories` maps each
    such category code to its distinct represented-item count. Pure facts —
    prose is composed in the application layer.
    """

    saved_outfit_count: int
    represented_item_ids: frozenset[str]
    represented_categories: dict[str, int]


@dataclass(frozen=True)
class WearEventRecord:
    """A `wardrobe_wear_events` row (owner-scoped read, STEP 15.3).

    One row = one wardrobe item worn. `wear_group_id` correlates the rows
    of one logging action (single-item wear = a group of one).
    `wardrobe_item_id` intentionally carries no FK (No-FK-to-trigger rule):
    rows survive item deletion and stale UUIDs resolve to nothing at read
    time — never fabricated, never inferred.
    """

    id: UUID
    user_id: UUID
    wardrobe_item_id: UUID
    worn_at: datetime
    wear_group_id: UUID
    idempotency_key: str
    created_at: datetime


@dataclass(frozen=True)
class WearGroupRecord:
    """A `wardrobe_wear_groups` ledger row (STEP 15.4B).

    The durable identity of one logical wear action: one user + one
    idempotency key = one group. `id` IS the `wear_group_id` shared by the
    action's `wardrobe_wear_events` rows. `item_ids` is the canonical
    request payload (sorted unique UUID strings) plus the worn instant —
    replay equivalence only, never intelligence input.
    """

    id: UUID
    user_id: UUID
    idempotency_key: str
    item_ids: list[str]
    worn_at: datetime
    created_at: datetime
    saved_look_id: Optional[UUID] = None


@dataclass(frozen=True)
class WearSummary:
    """Read-only wear-intelligence facts for one owner (STEP 15.6).

    Grounded ONLY in flat `wardrobe_wear_events` rows (never the
    `wardrobe_wear_groups.item_ids` ledger payload, never favorites, saved
    looks, recommendations, or created/updated timestamps). Every field is
    attributed to the owner's CURRENT `wardrobe_items`: historical rows
    whose item no longer exists are ignored everywhere, so
    `total_wears == sum(wear_counts.values()) ==
    sum(wears_by_category.values())` always holds.

    Determinism (fixed by `GetWearSummary` / `get_wear_summary`):
    - `wear_counts` / `last_worn` cover every current item (zeros / None
      included), keyed by canonical UUID string in sorted-id order.
    - `most_worn_item_ids`: items tied at the maximum wear count (empty
      when nothing was ever worn); ordered by last-worn desc, item id asc.
    - `least_worn_item_ids`: items tied at the minimum wear count over ALL
      current items — never-worn items included when present (empty only
      when the wardrobe itself is empty); never-worn (None) sorts before
      any instant, then last-worn asc, then item id asc.
    - `unworn_item_ids`: the zero-count subset of the above, item id asc.
    - `recently_worn_item_ids`: distinct current items whose last wear is
      at/after the caller-supplied `recent_since` cutoff (inclusive);
      ordered by last-worn desc, item id asc.
    - `wears_by_category`: categories of the owner's current items only
      (code-sorted, zero-filled); categories with no current items never
      appear.
    """

    total_wears: int
    wear_counts: dict[str, int]
    last_worn: dict[str, Optional[datetime]]
    most_worn_item_ids: list[str]
    least_worn_item_ids: list[str]
    unworn_item_ids: list[str]
    recently_worn_item_ids: list[str]
    wears_by_category: dict[str, int]


@dataclass(frozen=True)
class UserProfileRecord:
    """The owner's current profile projection (UC-6 `GET /v1/users/me`).

    ``settings`` is the contract's sparse container; no `settings` column
    exists in `user_state` yet (controlled keys arrive with the M2 module),
    so the SQL adapter returns an empty dict — never fabricated data.
    """

    user_id: UUID
    display_name: str
    style_profile: dict
    preferences: dict
    settings: dict
    flags: dict
    version: int


class AnalysisRunRepository(Protocol):
    def create(
        self,
        *,
        user_id: UUID,
        run_type: str,
        engine_version: str,
        input_media: Optional[dict] = None,
        knowledge_version: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> UUID: ...

    def get_for_user(self, *, user_id: UUID, run_id: UUID) -> Optional[AnalysisRunRecord]: ...

    def get_by_idempotency(
        self, *, user_id: UUID, idempotency_key: str
    ) -> Optional[AnalysisRunRecord]: ...

    def list_for_user(
        self, *, user_id: UUID, page: int, page_size: int
    ) -> tuple[list[AnalysisRunSummary], int]: ...

    def complete(
        self, *, run_id: UUID, user_id: UUID, status: str, result: Optional[dict]
    ) -> bool: ...

    def fail(self, *, run_id: UUID, user_id: UUID, error: Optional[dict]) -> bool: ...


def scalar_attribute_provenance(
    style_profile: Optional[dict[str, Any]], attribute: str
) -> Optional[dict[str, Any]]:
    """Read active metadata or describe a legacy value with unknown evidence."""
    if not isinstance(style_profile, dict):
        return None
    value = style_profile.get(attribute)
    if value is None or value == "":
        return None
    recorded = style_profile.get(f"_provenance_{attribute}")
    if isinstance(recorded, dict) and recorded.get("value") == value:
        return dict(recorded)
    return {
        "value": value,
        "source": "legacy",
        "source_run_id": None,
        "confidence": None,
        "observed_at": None,
        "confirmed_by_user": False,
        "confirmed_at": None,
    }


def scalar_observation_rejection(
    style_profile: dict[str, Any], attribute: str, confidence: float | None
) -> Literal["user_protected", "lower_confidence"] | None:
    """Explain the existing scalar analysis protection decision."""
    if attribute == "face_shape":
        from app.domain.facial_profile import SharedFacialProfile

        face = SharedFacialProfile.from_dict(style_profile.get("facial_profile")).face_shape
        if face.confirmed_by_user and face.is_usable():
            return "user_protected"
    previous = scalar_attribute_provenance(style_profile, attribute)
    if previous is None:
        return None
    if previous.get("confirmed_by_user") is True or previous.get("source") == "user":
        return "user_protected"
    recorded = previous.get("confidence")
    if isinstance(recorded, (int, float)) and (confidence is None or confidence < recorded):
        return "lower_confidence"
    return None


class AttributeHistoryRepository(Protocol):
    def verified_analysis_operation(
        self, *, user_id: UUID, run_id: UUID
    ) -> AttributeHistoryOperation: ...

    def append(
        self, *, user_id: UUID, event: AttributeHistoryEvent
    ) -> tuple[AttributeHistoryRecord, bool]:
        """Stage a record, returning (record, created); raise on conflicting replay."""
        ...

    def list_for_attribute(
        self, *, user_id: UUID, attribute_key: str, limit: int = 100
    ) -> list[AttributeHistoryRecord]: ...

    def list_for_owner(
        self,
        *,
        user_id: UUID,
        attribute_key: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[AttributeHistoryRecord]:
        """Owner-scoped, newest-first, bounded read across all attributes."""
        ...


class UserStateRepository(Protocol):
    def update_profile(
        self, *, user_id: UUID, style_profile: Optional[dict] = None,
        preferences: Optional[dict] = None, settings: Optional[dict] = None,
        current_appearance: Optional[dict] = None, expected_version: int | None = None,
        accepted_evidence: Optional[dict] = None,
        review_confirmed_beard_clear: bool | None = None,
    ) -> bool: ...

    def apply_attribute_action(
        self,
        *,
        user_id: UUID,
        attribute: str,
        operation: AttributeHistoryOperation,
        kind: AttributeEventKind,
        prepare: Callable[[int, dict], tuple[dict, AttributeHistoryEvidence] | None],
    ) -> UserProfileRecord | None: ...

    def get_style_profile(self, *, user_id: UUID) -> Optional[dict]: ...

    def get_profile(self, *, user_id: UUID) -> Optional[UserProfileRecord]: ...

    def update_preferences(self, *, user_id: UUID, preferences: dict) -> None: ...

    def update_settings(self, *, user_id: UUID, settings: dict) -> None: ...

    def update_style_profile(
        self,
        *,
        user_id: UUID,
        face_shape: Optional[str] = None,
        skin_tone: Optional[str] = None,
        body_type: Optional[str] = None,
        style_type: Optional[str] = None,
        source_run_id: Optional[str] = None,
        confidence: Optional[float] = None,
        confirmed_by_user: bool = False,
        source: Optional[str] = None,
        facial_profile: Optional[dict[str, Any]] = None,
        face_shape_evidence: Optional[FacialAttributeEvidence] = None,
        expected_version: Optional[int] = None,
        max_retries: int = 0,
    ) -> bool: ...

    def reconcile_facial_profile(
        self,
        *,
        user_id: UUID,
        reconcile: Callable[[dict], tuple[str | None, dict] | None],
        source_run_id: str | None = None,
        scalar_observations: dict[str, str] | None = None,
        observation_source: str | None = None,
        reprocessing_operation: AttributeHistoryOperation | None = None,
    ) -> dict | None: ...

    def get_attribute_provenance(
        self, style_profile: dict[str, Any], attribute: str
    ) -> Optional[dict[str, Any]]: ...


class SavedLookRepository(Protocol):
    def insert(
        self,
        *,
        user_id: UUID,
        look_id: Optional[str],
        title: str,
        source_context: str,
        snapshot: dict,
        idempotency_key: str,
        source_run_id: Optional[UUID],
    ) -> SavedLookRecord: ...

    def get_for_user(self, *, user_id: UUID, saved_look_id: UUID) -> Optional[SavedLookRecord]: ...

    def get_by_idempotency(
        self, *, user_id: UUID, idempotency_key: str
    ) -> Optional[SavedLookRecord]: ...

    def list_for_user(
        self, *, user_id: UUID, page: int, page_size: int
    ) -> tuple[list[SavedLookRecord], int]: ...

    def get_outfit_coverage(self, *, user_id: UUID) -> "SavedLookCoverage": ...

    def count_for_user(self, *, user_id: UUID) -> int: ...

    def delete(
        self, *, user_id: UUID, saved_look_id: UUID
    ) -> None: ...

    def commit(self) -> None: ...

    def rollback(self) -> None: ...


@dataclass(frozen=True)
class FeedbackEventRecord:
    """One append-only `feedback_events` row (M11, UC-32).

    Raw user reaction: `rating` is the submitted tag string (vocabulary
    pending the feedback design — stored verbatim, never normalized);
    at most one of `target_look_id` (catalog `looks.code`) /
    `target_saved_look_id` (owned `saved_looks.id`) is set.
    """

    id: UUID
    user_id: UUID
    target_look_id: Optional[str]
    target_saved_look_id: Optional[UUID]
    rating: str
    reason: Optional[str]
    idempotency_key: str
    occurred_at: datetime


class FeedbackRepository(Protocol):
    """Append-only reaction-history protocol — M11 (UC-32).

    Single INSERT per submit (tier 1, TRX-2 non-transactional value
    write — no signal, no activity, no second unit). Idempotent replay
    is keyed by `(user_id, idempotency_key)` (M7 precedent): the use
    case compares the canonical payload and returns the original row or
    raises conflict. No commit inside row methods — the owning use case
    commits (SavedLook precedent).
    """

    def insert(
        self,
        *,
        user_id: UUID,
        target_look_id: Optional[str],
        target_saved_look_id: Optional[UUID],
        rating: str,
        reason: Optional[str],
        idempotency_key: str,
    ) -> FeedbackEventRecord: ...

    def get_by_idempotency(
        self, *, user_id: UUID, idempotency_key: str
    ) -> Optional[FeedbackEventRecord]: ...

    def list_for_user(
        self, *, user_id: UUID, limit: int = 100
    ) -> list[FeedbackEventRecord]: ...

    def commit(self) -> None: ...

    def rollback(self) -> None: ...


class LookRepository(Protocol):
    """Minimal catalog-look existence read — M11 target validation.

    Only what UC-32 needs: resolving a submitted `targetLookId`
    (catalog `looks.code`) to its canonical code. System-owned, never
    user-scoped (KN catalog). Read-only — no commit, no write.
    """

    def get_by_code(self, *, code: str) -> Optional[str]: ...


class UserEventRepository(Protocol):
    """Event-calendar repository protocol — OW-1 owner-scoping (M8-A).

    Minimal foundation contract for the upcoming M8 CRUD use cases
    (UC-18/UC-19/UC-20): every row op is scoped to the caller's
    `user_id` (unknown/foreign ids resolve to `None`/no-op at this
    layer; the use case maps that to 404, never 403). No signal writes,
    no preference writes (R36 lives in the use case as a sequential
    second unit, DEC-015). No commit inside row methods — the owning
    use case commits (SavedLook precedent).
    """

    def create(
        self,
        *,
        user_id: UUID,
        title: str,
        event_type: str,
        event_date: date,
        event_time: Optional[time] = None,
        location: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> "UserEventRecord": ...

    def get_for_user(self, *, user_id: UUID, event_id: UUID) -> Optional["UserEventRecord"]: ...

    def list_for_user(
        self,
        *,
        user_id: UUID,
        from_date: Optional[date] = None,
        order: str = "asc",
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list["UserEventRecord"], int]: ...

    def update(
        self,
        *,
        user_id: UUID,
        event_id: UUID,
        title: str,
        event_type: str,
        event_date: date,
        event_time: Optional[time] = None,
        location: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Optional["UserEventRecord"]: ...

    def delete(
        self, *, user_id: UUID, event_id: UUID
    ) -> None: ...

    def commit(self) -> None: ...

    def rollback(self) -> None: ...


class EventTypeRepository(Protocol):
    """Read-only M8 event-type vocabulary protocol (M8-A).

    System-owned, never user-scoped (K9.1): only `active` rows, in
    deterministic `(sort_order, code)` order (DEC-015, 0005 precedent).
    Read-only — no commit, no write, no user data. Upcoming create/update
    validation resolves codes through here (unknown/inactive → 422).
    """

    def list_active(self) -> list["VocabularyRecord"]: ...

    def get_by_code(self, *, code: str) -> Optional["VocabularyRecord"]:
        """Return the active row for `code`, else `None`.

        Unknown AND inactive codes resolve to `None` so callers reject
        both with the same 422 (no existence oracle on deprecated codes).
        """
        ...


class WardrobeItemRepository(Protocol):
    """Wardrobe item repository protocol — OW-1 owner-scoping."""

    def get_for_user(
        self,
        *,
        user_id: UUID,
        page: int,
        page_size: int,
        category: Optional[str] = None,
        color: Optional[str] = None,
        sort: Optional[str] = None,
        order: str = "desc",
    ) -> tuple[list["WardrobeItemRecord"], int]: ...

    def get_by_id(
        self, *, user_id: UUID, item_id: UUID
    ) -> Optional["WardrobeItemRecord"]: ...

    def get_by_ids(
        self, *, user_id: UUID, item_ids: Sequence[UUID]
    ) -> list["WardrobeItemRecord"]: ...

    def create(
        self,
        *,
        user_id: UUID,
        name: str,
        category: str,
        color: str,
        material: Optional[str],
        isFavorite: bool,
        image_ref: Optional[dict[str, Any]] = None,
        fit: Optional[str] = None,
        fit_confidence: Optional[float] = None,
    ) -> "WardrobeItemRecord": ...

    def update(
        self,
        *,
        user_id: UUID,
        item_id: UUID,
        name: Optional[str],
        category: Optional[str],
        color: Optional[str],
        material: Optional[str],
        material_set: bool = False,
        isFavorite: Optional[bool],
        image_ref: Optional[dict[str, Any]] = None,
        image_ref_set: bool = False,
        fit: Optional[str] = None,
        fit_set: bool = False,
        fit_confidence: Optional[float] = None,
        fit_confidence_set: bool = False,
    ) -> Optional["WardrobeItemRecord"]: ...

    def delete(
        self, *, user_id: UUID, item_id: UUID
    ) -> None: ...

    def get_insight_summary(self, *, user_id: UUID) -> "WardrobeInsightSummary": ...

    def commit(self) -> None: ...

    def rollback(self) -> None: ...


class WearEventRepository(Protocol):
    """Wear-event repository protocol — OW-1 owner-scoping (STEP 15.3).

    Minimal contract for the 15.4 use-case layer (`LogWearEvents` /
    `ListWearEvents`); the SQL implementation lands with the API step.
    `wardrobe_item_id` values are validated against the owner's current
    wardrobe by the caller (unknown/foreign IDs → 404, never 403).
    """

    def log(
        self,
        *,
        user_id: UUID,
        wardrobe_item_id: UUID,
        worn_at: datetime,
        wear_group_id: UUID,
        idempotency_key: str,
    ) -> "WearEventRecord": ...

    def get_by_idempotency(
        self, *, user_id: UUID, idempotency_key: str
    ) -> list["WearEventRecord"]: ...

    def list_for_user(
        self,
        *,
        user_id: UUID,
        page: int,
        page_size: int,
        item_id: Optional[UUID] = None,
    ) -> tuple[list["WearEventRecord"], int]: ...

    def get_wear_summary(
        self, *, user_id: UUID, recent_since: datetime
    ) -> "WearSummary":
        """Read-only wear-intelligence facts for one owner (STEP 15.6).

        `recent_since` is an aware UTC cutoff owned by the caller
        (`GetWearSummary` derives it from its recent-wear window).
        """
        ...

    def commit(self) -> None: ...

    def rollback(self) -> None: ...


class WearGroupRepository(Protocol):
    """Wear-group ledger protocol — OW-1 owner-scoping (STEP 15.4B).

    Minimal contract for the logical wear action's durable identity
    (`LogWearEvents` writes the group first in the same transaction, then
    the action's `wardrobe_wear_events` rows). Not a generic idempotency
    framework: one table, two ops, worn only by the wear surface.
    """

    def create_group(
        self,
        *,
        user_id: UUID,
        idempotency_key: str,
        item_ids: list[str],
        worn_at: datetime,
        saved_look_id: Optional[UUID] = None,
    ) -> "WearGroupRecord": ...

    def get_by_idempotency(
        self, *, user_id: UUID, idempotency_key: str
    ) -> Optional["WearGroupRecord"]: ...

    def outfit_wear_stats(
        self, *, user_id: UUID, saved_look_ids: Sequence[UUID]
    ) -> dict[UUID, tuple[int, datetime]]: ...

    def commit(self) -> None: ...

    def rollback(self) -> None: ...


class LearningSignalRepository(Protocol):
    def insert_look_saved(
        self,
        *,
        user_id: UUID,
        signal_type: str = "look_saved",
        label: str,
        context: Optional[dict],
    ) -> None: ...

    def list_recent_labels(self, *, user_id: UUID, limit: int) -> list[str]:
        """Return the user's newest signal labels first (owner-scoped).

        Read surface for `GET /v1/learning/summary` recents (M10-B,
        DEC-020 §E): server-owned `label` strings only — never type,
        context, or timestamps.
        """
        ...

    def list_occurred_at_in_range(
        self,
        *,
        user_id: UUID,
        start_utc: datetime,
        end_utc: datetime,
    ) -> list[datetime]:
        """Return signal timestamps within [start_utc, end_utc) for user_id."""
        ...

    def commit(self) -> None: ...

    def rollback(self) -> None: ...


@dataclass(frozen=True)
class WeeklySnapshotRecord:
    """Immutable weekly Style Journey progress snapshot (SJ1)."""

    id: UUID
    user_id: UUID
    week_start: date
    week_end: date
    timezone: str
    style_score: int
    base_points: int
    wardrobe_points: int
    saved_points: int
    styled_days_count: int
    signals_count: int
    aggregation_policy: str
    recorded_at: datetime


class StyleJourneySnapshotRepository(Protocol):
    """Owner-scoped, insert-only repository for weekly Style Journey snapshots (SJ1)."""

    def record_if_absent(
        self,
        *,
        user_id: UUID,
        week_start: date,
        week_end: date,
        timezone_name: str,
        style_score: int,
        base_points: int,
        wardrobe_points: int,
        saved_points: int,
        styled_days_count: int,
        signals_count: int,
        aggregation_policy: str,
    ) -> tuple[WeeklySnapshotRecord, bool]:
        """Insert snapshot if (user_id, week_start) does not exist; return (record, created)."""
        ...

    def get_for_week(
        self, *, user_id: UUID, week_start: date
    ) -> Optional[WeeklySnapshotRecord]:
        """Return the snapshot for (user_id, week_start), or None."""
        ...

    def list_for_user(
        self, *, user_id: UUID, limit: Optional[int] = None
    ) -> list[WeeklySnapshotRecord]:
        """Return snapshots for user_id ordered by week_start DESC."""
        ...

    def commit(self) -> None: ...

    def rollback(self) -> None: ...


class ActivityDayRepository(Protocol):
    """Streak-history seam (E9, P1, M10-A).

    Minimal on purpose: the per-signal upsert plus the styled-day read
    the streak derivation needs. No speculative CRUD — history rows are
    never edited or deleted while the account lives (PR-5).
    """

    def upsert_styled_day(self, *, user_id: UUID, day: date) -> None:
        """Mark the user's calendar day styled (idempotent per day)."""
        ...

    def list_styled_days(self, *, user_id: UUID) -> list[date]:
        """Return the user's styled days (owner-scoped)."""
        ...


@dataclass(frozen=True)
class VocabularyRecord:
    """One active system-owned vocabulary row (M5 knowledge reads, STEP 19.5).

    Knowledge-only facts (`code`/`label`/`sort_order` from
    `wardrobe_categories` or `colors`); never user-scoped, never user data.
    """

    code: str
    label: str
    sort_order: int


class VocabularyRepository(Protocol):
    """Read-only system vocabulary protocol — M5 `#19`/`#20` (STEP 19.5).

    Lists active rows in deterministic `(sort_order, code)` order.
    Implementations never expose user rows through this port (KN-9).
    """

    def list_active(self) -> list["VocabularyRecord"]: ...


@dataclass(frozen=True)
class AuthAccountRecord:
    """An auth identity row (D-AUTH-1, M1).

    The (provider, subject) pair IS the account identity (BC-1);
    `password_hash` is the provider-side credential (bcrypt, never the
    password). `register_idempotency_key` is the C-12 replay key of the
    register call that created the account (None for legacy rows).
    """

    user_id: UUID
    auth_provider: str
    auth_subject: str
    display_name: str
    password_hash: Optional[str]
    register_idempotency_key: Optional[str]


@dataclass(frozen=True)
class AuthSessionRecord:
    """One R51 device/session row (D-AUTH-1, M1).

    `token_digest` identifies the row without persisting the bearer
    token; `revoked_at` stamps logout; `expires_at` bounds lifetime.
    """

    id: UUID
    user_id: UUID
    token_digest: str
    expires_at: datetime
    revoked_at: Optional[datetime]


class AuthRepository(Protocol):
    """Account + session seam for the auth module (D-AUTH-1, M1).

    Minimal on purpose: account lookup/creation by the opaque
    (provider, subject) identity plus session issue/lookup/revoke.
    Password hashing and token minting live in the infrastructure auth
    adapter (`app/infrastructure/auth.py`) — never here, never in
    domain logic (F-3/DR-1: domain sees `user_id` only).
    """

    def find_account(
        self, *, auth_provider: str, auth_subject: str
    ) -> Optional[AuthAccountRecord]: ...

    def create_account(
        self,
        *,
        auth_provider: str,
        auth_subject: str,
        display_name: str,
        password_hash: Optional[str],
        idempotency_key: Optional[str],
    ) -> AuthAccountRecord: ...

    def create_session(
        self,
        *,
        session_id: UUID,
        user_id: UUID,
        token_digest: str,
        expires_at: datetime,
    ) -> AuthSessionRecord: ...

    def find_session(
        self, *, token_digest: str
    ) -> Optional[AuthSessionRecord]: ...

    def revoke_session(self, *, session_id: UUID) -> None: ...

    def delete_account(self, *, user_id: UUID) -> bool: ...

    def commit(self) -> None: ...

    def rollback(self) -> None: ...


class DiscoveryRepository(Protocol):
    """Persistence boundary for one Discovery collection run (D3).

    Kept deliberately narrow: the collection service orchestrates the
    workflow, this port only persists. The SQL adapter lives in
    ``app.infrastructure.db.repositories``; tests substitute an in-memory
    fake to exercise adapter/failure paths without a database.
    """

    def start_run(self, *, source: str) -> UUID: ...

    def insert_raw_if_absent(
        self,
        *,
        run_id: UUID,
        source: str,
        source_record_id: Optional[str],
        payload: object,
        payload_hash: str,
        source_timestamp: Optional[datetime],
    ) -> tuple[UUID, bool]:
        """Insert one verbatim raw record; return ``(id, created)``.

        ``created`` is ``False`` when an identical ``(source, payload_hash)``
        already exists — the existing id is returned and no row is added.
        """
        ...

    def mark_raw(self, *, raw_id: UUID, status: str, error: Optional[str]) -> None: ...

    def upsert_product(
        self,
        *,
        product: "NormalizedProduct",
        run_id: UUID,
        source: str,
        source_product_id: str,
        raw_id: UUID,
        payload_hash: str,
    ) -> "IdentityDecision":
        """Persist a listing and return its resolved canonical identity.

        Applies the conservative policy in
        ``app.domain.services.product_identity``: exact source identity
        updates the existing product; a verified GTIN match attaches the
        listing to that product without overwriting its canonical fields; a
        possible match creates a separate product and reports the candidates.

        Also appends one ``product_observations`` row for the listing, in the
        same transaction as the product/mapping write, so a failed write never
        leaves a product without its observation (or vice versa). The source
        timestamp is taken from ``product.observed_at``; the observation's own
        ``observed_at`` is the collection time.
        """
        ...

    def finish_run(
        self,
        *,
        run_id: UUID,
        status: str,
        fetched: int,
        inserted: int,
        updated: int,
        skipped: int,
        failed: int,
        error_summary: Optional[str],
    ) -> None: ...

    def rollback(self) -> None:
        """Drop a failed unit of work so a poisoned session can finish the run."""
        ...

    def prune_expired_source_records(
        self,
        *,
        source: str,
        older_than: datetime,
        batch_limit: int = 1000,
    ) -> int:
        """Prune raw source records for a specific source older than a cutoff date.

        Strictly scoped to rows matching ``source``.
        Deletes at most ``batch_limit`` records per transaction for bounded, idempotent cleanup.
        Returns the count of pruned records.
        """
        ...

    def count_expired_source_records(
        self,
        *,
        source: str,
        older_than: datetime,
    ) -> int:
        """Count raw source records for a specific source older than a cutoff date."""
        ...


@dataclass(frozen=True)
class ProductVariantRecord:
    """Variant metadata (size, color, SKU, GTIN) for a product (DISCOVERY-10B-3)."""

    id: UUID
    sku: Optional[str] = None
    gtin: Optional[str] = None
    size: Optional[str] = None
    color: Optional[str] = None
    attributes: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ProductOfferRecord:
    """One retailer's commercial offer for a canonical product (DISCOVERY-10B-2)."""

    id: UUID
    retailer_id: UUID
    retailer_name: str
    retailer_slug: str
    price: float
    product_url: str
    currency: str = "INR"
    availability: bool = True
    in_stock: bool = True
    original_price: Optional[float] = None
    affiliate_url: Optional[str] = None
    last_checked_at: Optional[datetime] = None
    retailer_domain: str = ""
    variant: Optional[ProductVariantRecord] = None
    product_id: Optional[UUID] = None
    is_active: bool = True


@dataclass(frozen=True)
class CatalogProductRecord:
    """One normalized catalog product shaped for domain use cases (DISCOVERY-03).

    Derived from the canonical ``products`` table. Unprovided fields stay
    ``None`` (or empty) — never fabricated. ``price`` is exact numeric INR.
    ``image_urls`` holds provider CDN URLs only (never binaries).
    ``is_synthetic`` / ``is_fixture`` explicitly flag test fixtures.
    ``offers`` contains all active multi-retailer commercial offers.
    """

    id: UUID
    title: str
    brand: Optional[str] = None
    category: Optional[str] = None
    subcategory: Optional[str] = None
    attributes: dict[str, Any] = field(default_factory=dict)
    price: Optional[float] = None
    currency: Optional[str] = None
    availability: Optional[bool] = None
    product_url: Optional[str] = None
    image_urls: tuple[str, ...] = ()
    offers: tuple[ProductOfferRecord, ...] = ()
    first_seen_at: Optional[datetime] = None
    last_verified_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @property
    def is_synthetic(self) -> bool:
        return bool(self.attributes.get("synthetic", False))

    @property
    def is_fixture(self) -> bool:
        return bool(self.attributes.get("fixture", False))

    @property
    def material(self) -> Optional[str]:
        val = self.attributes.get("material")
        return str(val) if val is not None else None

    @property
    def color(self) -> Optional[str]:
        val = self.attributes.get("color")
        return str(val) if val is not None else None

    @property
    def fit(self) -> Optional[str]:
        val = self.attributes.get("fit")
        return str(val) if val is not None else None

    @property
    def silhouette(self) -> Optional[str]:
        val = self.attributes.get("silhouette")
        return str(val) if val is not None else None

    @property
    def season(self) -> Optional[str]:
        val = self.attributes.get("season")
        return str(val) if val is not None else None

    @property
    def style_tags(self) -> tuple[str, ...]:
        val = self.attributes.get("style_tags")
        if isinstance(val, (list, tuple)):
            return tuple(str(x) for x in val)
        return ()

    @property
    def gtin(self) -> Optional[str]:
        identifiers = self.attributes.get("identifiers")
        if isinstance(identifiers, dict):
            val = identifiers.get("gtin")
            return str(val) if val is not None else None
        return None


CatalogProduct = CatalogProductRecord


@dataclass(frozen=True)
class ProductFilterCriteria:
    """Hard filter specifications for catalog product candidate retrieval (DISCOVERY-03)."""

    categories: Optional[tuple[str, ...]] = None
    exclude_categories: Optional[tuple[str, ...]] = None
    subcategories: Optional[tuple[str, ...]] = None
    exclude_subcategories: Optional[tuple[str, ...]] = None
    brands: Optional[tuple[str, ...]] = None
    exclude_brands: Optional[tuple[str, ...]] = None
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    currency: Optional[str] = None
    materials: Optional[tuple[str, ...]] = None
    colors: Optional[tuple[str, ...]] = None
    fits: Optional[tuple[str, ...]] = None
    silhouettes: Optional[tuple[str, ...]] = None
    in_stock_only: Optional[bool] = None
    include_synthetic: bool = True
    has_price: Optional[bool] = None
    has_images: Optional[bool] = None
    ffo_concepts: Optional[tuple[str, ...]] = None
    q: Optional[str] = None


class ProductCandidateRepository(Protocol):
    """Persistence read boundary for catalog candidate retrieval (DISCOVERY-03)."""

    def get_by_id(self, product_id: UUID) -> Optional[CatalogProductRecord]: ...

    def count_candidates(self, criteria: ProductFilterCriteria) -> int: ...

    def get_candidates(
        self,
        criteria: ProductFilterCriteria,
        *,
        sort_order: str = "newest",
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[CatalogProductRecord, ...]: ...

    def get_product_offers(
        self, product_id: UUID
    ) -> tuple[ProductOfferRecord, ...]: ...

    def get_offer_by_id(
        self, offer_id: UUID
    ) -> Optional[ProductOfferRecord]: ...




class TrendRepository(Protocol):
    """Read boundary for the D6 trend engine.

    Reads historical observations for a half-open window ``[start, end)`` and
    shapes them for the pure engine in ``app.domain.services.trends``. Strictly
    read-only: no writes, no migration, no clock. The SQL adapter lives in
    ``app.infrastructure.db.repositories``.
    """

    def observations_in_window(
        self, *, window_start: datetime, window_end: datetime
    ) -> "tuple[ObservationEvidence, ...]":
        """Observation evidence with ``observed_at`` in ``[start, end)``."""
        ...


@dataclass(frozen=True)
class SearchInterestEvidence:
    """One stored search-interest observation shaped for a read boundary (D9B).

    A concept-level **relative** signal — no product, no price. ``value`` is
    ``None`` whenever ``value_status`` is not ``present`` (never zero).
    ``observed_at`` is collection time; ``source_timestamp`` is provider time.
    ``synthetic`` marks fixture/test evidence.
    """

    source: str
    metric: str
    query_kind: str
    query_key: str
    query_display: str
    geo_scope: str
    geo_scope_type: str
    aggregation_interval: str
    period_start: datetime
    period_end: datetime
    value: Optional[float]
    value_scale: str
    value_status: str
    is_relative: bool
    source_timestamp: Optional[datetime]
    observed_at: datetime
    query_config_version: str
    synthetic: bool


class SearchInterestRepository(Protocol):
    """Persistence boundary for search-interest observations (D9B).

    Deliberately separate from ``DiscoveryRepository``: a search-interest
    observation is a concept-level signal, not a product listing, and must not
    reuse the product path. The collection workflow still uses the existing
    ``DiscoveryRepository`` for its run + verbatim raw-record bookkeeping.
    """

    def insert_observation(
        self,
        *,
        observation: "SearchInterestObservation",
        run_id: UUID,
        raw_id: UUID,
        payload_hash: str,
    ) -> tuple[UUID, bool]:
        """Append one observation; return ``(id, created)``.

        ``created`` is ``False`` when the observation already exists (same raw
        record, or the same natural key from a differently-hashed payload), so
        repeated collection never inflates a series.
        """
        ...

    def observations_in_window(
        self, *, window_start: datetime, window_end: datetime
    ) -> "tuple[SearchInterestEvidence, ...]":
        """Observations whose period is fully contained in ``[start, end)``.

        Read-only; ordered by ``(query_key, geo_scope, period_start)``.
        """
        ...


@runtime_checkable
class MediaAttentionRepository(Protocol):
    """Persistence boundary for media-attention observations (D9B).

    Deliberately separate from ``DiscoveryRepository`` and ``SearchInterestRepository``:
    a media-attention observation is an aggregated concept-level editorial press signal
    derived from clustered news articles, not a search query index or product listing.
    """

    def insert_observation_with_contributing_records(
        self,
        *,
        observation: "MediaAttentionObservation",
        run_id: Optional[UUID],
        contributing_records: Sequence["ContributingRecordAssignment"] = (),
    ) -> tuple[UUID, bool]:
        """Atomically persist one observation and its contributing records.

        Returns ``(observation_id, created)``.
        - If an observation with the same natural key already exists, returns
          ``(existing_id, False)`` without overwriting the existing observation.
        - Idempotently ensures all provided contributing records are linked
          (relinking any missing/pruned records) while maintaining atomicity.
        """
        ...

    def relink_contributing_records(
        self,
        *,
        observation_id: UUID,
        contributing_records: Sequence["ContributingRecordAssignment"],
    ) -> int:
        """Insert missing join records for an existing observation.

        Returns count of newly linked records. Resets ``provenance_pruned = False``.
        """
        ...

    def observations_in_window(
        self,
        *,
        window_start: datetime,
        window_end: datetime,
        query_key: Optional[str] = None,
        geo_scope: Optional[str] = None,
    ) -> tuple["MediaAttentionEvidence", ...]:
        """Observations whose period is fully contained in ``[window_start, window_end)``.

        Read-only; ordered by ``(query_key, geo_scope, period_start)``.
        """
        ...

    def get_contributing_records(
        self,
        *,
        observation_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple["ContributingRecordAssignment", ...]:
        """Read drill-down contributing record assignments for an observation."""
        ...

    def prune_expired_raw_records(
        self,
        *,
        older_than: datetime,
    ) -> int:
        """Prune raw source records older than a cutoff date.

        Cascades link removal, marks parent observations as ``provenance_pruned = True``,
        and returns the number of pruned raw records.
        """
        ...


@dataclass(frozen=True)
class DiscoveryEventRecord:
    """Canonical domain representation of a persisted discovery interaction event."""

    id: UUID
    user_id: Optional[UUID]
    guest_session_id: Optional[UUID]
    event_type: str
    target_type: str
    target_id: str
    product_id: Optional[UUID]
    surface: str
    position: Optional[int]
    client_event_id: UUID
    payload_hash: str
    metadata: dict[str, Any]
    client_occurred_at: datetime
    received_at: datetime


@runtime_checkable
class DiscoveryEventRepository(Protocol):
    """Discovery interaction events persistence seam (DISCOVERY-10A)."""

    def persist_events_batch(
        self,
        *,
        events: Sequence[dict[str, Any]],
        user_id: Optional[UUID],
        guest_session_id: Optional[UUID],
    ) -> list[tuple[UUID, str, bool]]:
        """Persist a batch of events atomically in a single database transaction.

        Returns a list of (client_event_id, status, replayed).
        - status: 'accepted' or 'acknowledged'
        - replayed: True if already persisted with identical payload_hash
        - If client_event_id already exists with conflicting payload_hash, raises ApiError(409)
        """
        ...

    def get_existing_product_ids(self, product_ids: set[UUID]) -> set[UUID]:
        """Validate which product UUIDs exist in the products table."""
        ...


@dataclass(frozen=True)
class TryOnJobRecord:
    """A `tryon_jobs` row (OW-1 owner-scoped)."""

    id: UUID
    user_id: UUID
    outfit_source: str
    garment_id: Optional[UUID]
    garment_ids: tuple[str, ...]
    provider: str
    status: str
    consent_version: str
    consent_accepted_at: datetime
    created_at: datetime
    updated_at: datetime
    person_media_ref: Optional[dict[str, Any]] = None
    result_media_ref: Optional[dict[str, Any]] = None
    idempotency_key: Optional[str] = None
    request_fingerprint: Optional[str] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    retry_count: int = 0
    retry_of_job_id: Optional[UUID] = None
    processing_started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    image_bytes: Optional[bytes] = None
    worker_id: Optional[str] = None
    lease_token: Optional[UUID] = None
    lease_expires_at: Optional[datetime] = None


REFUNDED_TRYON_ERROR_CODES: frozenset[str] = frozenset(
    {
        "PROVIDER_TRANSIENT_FAILURE",
        "PROVIDER_AUTH_ERROR",
        "PROVIDER_CONFIG_ERROR",
        "PROVIDER_QUOTA_EXCEEDED",
        "STORAGE_FAILURE",
        "INTERRUPTED_BY_RESTART",
        "STALE_JOB_TIMEOUT",
    }
)


def has_post_dispatch_provider_acceptance(
    person_media_ref: Optional[dict[str, Any]],
) -> bool:
    """Return True if persisted provider metadata shows Genlook accepted or may have received dispatch."""
    if not isinstance(person_media_ref, dict):
        return False
    gl = person_media_ref.get("genlook")
    if not isinstance(gl, dict):
        return False
    if gl.get("refunded") is True:
        return False
    gen_id = gl.get("generationId")
    if (
        isinstance(gen_id, str)
        and gen_id.strip()
        and gl.get("generationStatus") != "FAILED"
    ):
        return True
    pending_key = gl.get("pendingIdempotencyKey")
    if isinstance(pending_key, str) and pending_key.strip():
        return True
    credits_charged = gl.get("creditsCharged")
    if (
        isinstance(credits_charged, (int, float))
        and not isinstance(credits_charged, bool)
        and credits_charged > 0
    ):
        return True
    return False


def job_counts_toward_daily_quota(job: TryOnJobRecord) -> bool:
    """Centralized daily Try-On quota-accounting rule (P5.3F).

    - ``queued``, ``processing``, ``completed``: counts as 1.
    - ``failed``: refunded (False) when ``error_code`` is in
      ``REFUNDED_TRYON_ERROR_CODES``; otherwise counts as 1.
    - ``cancelled``: counts as 1 if persisted provider metadata indicates
      Genlook accepted the generation or dispatch/acceptance is ambiguous;
      refunded (False) if cancelled before provider dispatch.
    """
    if job.status == "failed":
        return job.error_code not in REFUNDED_TRYON_ERROR_CODES
    if job.status == "cancelled":
        return has_post_dispatch_provider_acceptance(job.person_media_ref)
    return True


class TryOnJobRepository(Protocol):
    """Repository port for durable virtual try-on jobs (Phase 5C)."""

    def create(
        self,
        *,
        job_id: UUID,
        user_id: UUID,
        outfit_source: str,
        garment_id: Optional[UUID],
        garment_ids: list[str],
        provider: str,
        status: str,
        consent_version: str,
        consent_accepted_at: datetime,
        person_media_ref: Optional[dict[str, Any]] = None,
        idempotency_key: Optional[str] = None,
        request_fingerprint: Optional[str] = None,
    ) -> TryOnJobRecord:
        ...

    def create_with_quota(
        self,
        *,
        job_id: UUID,
        user_id: UUID,
        outfit_source: str,
        garment_id: Optional[UUID],
        garment_ids: list[str],
        provider: str,
        status: str,
        consent_version: str,
        consent_accepted_at: datetime,
        person_media_ref: Optional[dict[str, Any]] = None,
        idempotency_key: str,
        request_fingerprint: str,
        day: date,
        daily_quota: int,
        concurrent_limit: int,
    ) -> tuple[TryOnJobRecord, bool]:
        ...

    def get_by_id(
        self,
        *,
        user_id: UUID,
        job_id: UUID,
    ) -> Optional[TryOnJobRecord]:
        ...

    def update_status(
        self,
        *,
        job_id: UUID,
        status: str,
        processing_started_at: Optional[datetime] = None,
        completed_at: Optional[datetime] = None,
    ) -> Optional[TryOnJobRecord]:
        ...

    def update_result(
        self,
        *,
        job_id: UUID,
        result_media_ref: dict[str, Any],
        completed_at: datetime,
    ) -> Optional[TryOnJobRecord]:
        ...

    def update_failure(
        self,
        *,
        job_id: UUID,
        error_code: str,
        error_message: str,
        completed_at: datetime,
    ) -> Optional[TryOnJobRecord]:
        ...

    def update_retry(
        self,
        *,
        job_id: UUID,
        retry_count: int,
        status: str = "queued",
    ) -> Optional[TryOnJobRecord]:
        ...

    def delete(
        self,
        *,
        user_id: UUID,
        job_id: UUID,
    ) -> bool:
        ...

    def find_by_idempotency_key(
        self,
        *,
        user_id: UUID,
        idempotency_key: str,
    ) -> Optional[TryOnJobRecord]:
        ...

    def find_by_status(
        self,
        *,
        status: str,
    ) -> list[TryOnJobRecord]:
        ...

    def count_today_jobs(
        self,
        *,
        user_id: UUID,
        day: date,
    ) -> int:
        ...

    def count_active_jobs(
        self,
        *,
        user_id: UUID,
    ) -> int:
        """Count active (queued or processing) jobs for concurrent quota enforcement."""
        ...

    def find_expired_jobs(
        self,
        *,
        status: str,
        older_than: datetime,
    ) -> list[TryOnJobRecord]:
        """Find jobs with given status created or completed before older_than timestamp."""
        ...

    def find_jobs_with_unpurged_person_photo(
        self,
        *,
        older_than: datetime,
    ) -> list[TryOnJobRecord]:
        """Find jobs that still hold person_media_ref older than threshold."""
        ...

    def clear_person_media_ref(
        self,
        *,
        job_id: UUID,
    ) -> bool:
        """Clear person_media_ref after person photo retention expiry."""
        ...

    def update_person_media_ref(
        self,
        *,
        job_id: UUID,
        person_media_ref: dict[str, Any],
    ) -> Optional[TryOnJobRecord]:
        """Update person_media_ref metadata (e.g. Genlook imageId/generationId) on a job."""
        ...

    def find_reusable_genlook_image_id(
        self,
        *,
        user_id: UUID,
        person_digest: str,
        consent_version: str,
        min_created_at: datetime,
        now: datetime,
    ) -> Optional[str]:
        """Find a valid non-expired Genlook imageId owned by the same user with matching consent & digest."""
        ...


@dataclass(frozen=True)
class StylePreparationTaskRecord:
    """Owner-scoped preparation task row linked to a StructuredGoal."""

    id: UUID
    user_id: UUID
    goal_id: UUID
    title: str
    description: Optional[str]
    lifecycle_state: str
    is_completed: bool
    completed_at: Optional[datetime]
    source: str
    linked_resource_id: Optional[str]
    linked_resource_type: Optional[str]
    linked_resource_revision: Optional[str]
    sort_order: int
    version: int
    idempotency_key: Optional[str]
    created_at: datetime
    updated_at: datetime


@runtime_checkable
class StylePreparationTaskRepository(Protocol):
    """Owner-scoped repository for Style Progress preparation tasks (H05.5-B)."""

    def list_for_user(
        self,
        *,
        user_id: UUID,
        goal_id: Optional[UUID] = None,
        include_archived: bool = False,
    ) -> list[StylePreparationTaskRecord]:
        ...

    def get_for_user(
        self,
        *,
        user_id: UUID,
        task_id: UUID,
    ) -> Optional[StylePreparationTaskRecord]:
        ...

    def get_by_idempotency_key(
        self,
        *,
        user_id: UUID,
        idempotency_key: str,
    ) -> Optional[StylePreparationTaskRecord]:
        ...

    def create(
        self,
        *,
        user_id: UUID,
        goal_id: UUID,
        title: str,
        description: Optional[str],
        source: str,
        linked_resource_id: Optional[str],
        linked_resource_type: Optional[str],
        linked_resource_revision: Optional[str],
        sort_order: int,
        idempotency_key: Optional[str],
    ) -> StylePreparationTaskRecord:
        ...

    def update(
        self,
        *,
        user_id: UUID,
        task_id: UUID,
        expected_version: int,
        title: Optional[str] = None,
        description: Optional[str] = None,
        description_set: bool = False,
        lifecycle_state: Optional[str] = None,
        is_completed: Optional[bool] = None,
        completed_at: Optional[datetime] = None,
        completed_at_set: bool = False,
        sort_order: Optional[int] = None,
    ) -> Optional[StylePreparationTaskRecord]:
        """Update task if `(user_id, task_id, expected_version)` matches; return None on conflict/missing."""
        ...


@dataclass(frozen=True)
class StyleRoutineRecord:
    """Authoritative owner-scoped routine row (`style_routines`)."""

    id: UUID
    user_id: UUID
    goal_id: Optional[UUID]
    linked_resource_id: Optional[str]
    linked_resource_type: Optional[str]
    linked_resource_revision: Optional[str]
    title: str
    description: Optional[str]
    domain: str
    source: str
    explicitly_accepted: bool
    lifecycle_state: str
    timezone: str
    current_schedule_revision: int
    schedule_revisions: list[dict[str, Any]]
    pause_periods: list[dict[str, Any]]
    started_on: date
    version: int
    idempotency_key: Optional[str]
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class StyleRoutineCheckInRecord:
    """Authoritative owner-scoped routine check-in row (`style_routine_check_ins`)."""

    id: UUID
    user_id: UUID
    routine_id: UUID
    scheduled_date: date
    schedule_revision: int
    status: str
    completed_at: Optional[datetime]
    corrected_at: Optional[datetime]
    correction_reason: Optional[str]
    version: int
    idempotency_key: Optional[str]
    created_at: datetime
    updated_at: datetime


@runtime_checkable
class StyleRoutineRepository(Protocol):
    """Owner-scoped routine persistence for H05.5-C Style Progress."""

    def list_for_user(
        self,
        *,
        user_id: UUID,
        include_archived: bool = False,
    ) -> list[StyleRoutineRecord]:
        ...

    def get_for_user(
        self,
        *,
        user_id: UUID,
        routine_id: UUID,
    ) -> Optional[StyleRoutineRecord]:
        ...

    def get_for_update(
        self,
        *,
        user_id: UUID,
        routine_id: UUID,
    ) -> Optional[StyleRoutineRecord]:
        ...

    def get_by_idempotency_key(
        self,
        *,
        user_id: UUID,
        idempotency_key: str,
    ) -> Optional[StyleRoutineRecord]:
        ...

    def create(
        self,
        *,
        user_id: UUID,
        goal_id: Optional[UUID],
        linked_resource_id: Optional[str],
        linked_resource_type: Optional[str],
        linked_resource_revision: Optional[str],
        title: str,
        description: Optional[str],
        domain: str,
        source: str,
        explicitly_accepted: bool,
        timezone_name: str,
        schedule_revisions: list[dict[str, Any]],
        started_on: date,
        idempotency_key: Optional[str],
    ) -> StyleRoutineRecord:
        ...

    def update(
        self,
        *,
        user_id: UUID,
        routine_id: UUID,
        expected_version: int,
        title: Optional[str] = None,
        description: Optional[str] = None,
        description_set: bool = False,
        domain: Optional[str] = None,
        goal_id: Optional[UUID] = None,
        goal_id_set: bool = False,
        lifecycle_state: Optional[str] = None,
        timezone_name: Optional[str] = None,
        current_schedule_revision: Optional[int] = None,
        schedule_revisions: Optional[list[dict[str, Any]]] = None,
        pause_periods: Optional[list[dict[str, Any]]] = None,
    ) -> Optional[StyleRoutineRecord]:
        ...


@runtime_checkable
class StyleRoutineCheckInRepository(Protocol):
    """Owner-scoped routine check-in persistence for H05.5-C Style Progress."""

    def list_for_routine(
        self,
        *,
        user_id: UUID,
        routine_id: UUID,
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> list[StyleRoutineCheckInRecord]:
        ...

    def list_for_user(
        self,
        *,
        user_id: UUID,
    ) -> list[StyleRoutineCheckInRecord]:
        ...

    def get_for_date(
        self,
        *,
        user_id: UUID,
        routine_id: UUID,
        scheduled_date: date,
    ) -> Optional[StyleRoutineCheckInRecord]:
        ...

    def get_by_idempotency_key(
        self,
        *,
        user_id: UUID,
        idempotency_key: str,
    ) -> Optional[StyleRoutineCheckInRecord]:
        ...

    def upsert_check_in(
        self,
        *,
        user_id: UUID,
        routine_id: UUID,
        scheduled_date: date,
        schedule_revision: int,
        status: str,
        completed_at: Optional[datetime],
        corrected_at: Optional[datetime],
        correction_reason: Optional[str],
        idempotency_key: Optional[str],
    ) -> StyleRoutineCheckInRecord:
        ...


@dataclass(frozen=True)
class StyleChallengeRecord:
    """Owner-scoped style challenge instance (H05.5-D)."""

    id: UUID
    user_id: UUID
    challenge_key: str
    challenge_revision: int
    title: str
    domain: str
    status: str
    explicitly_accepted: bool
    goal_id: Optional[UUID]
    linked_resource_id: Optional[str]
    linked_resource_type: Optional[str]
    linked_resource_revision: Optional[str]
    activities_state: list[dict[str, Any]]
    progress_completed: int
    progress_total: int
    customer_confirmation_note: Optional[str]
    accepted_at: Optional[datetime]
    paused_at: Optional[datetime]
    completed_at: Optional[datetime]
    withdrawn_at: Optional[datetime]
    version: int
    idempotency_key: Optional[str]
    created_at: datetime
    updated_at: datetime


@runtime_checkable
class StyleChallengeRepository(Protocol):
    """Owner-scoped challenge persistence for H05.5-D."""

    def list_for_user(self, *, user_id: UUID) -> list[StyleChallengeRecord]:
        ...

    def get_for_user(
        self, *, user_id: UUID, challenge_id: UUID, for_update: bool = False
    ) -> Optional[StyleChallengeRecord]:
        ...

    def get_by_idempotency_key(
        self, *, user_id: UUID, idempotency_key: str
    ) -> Optional[StyleChallengeRecord]:
        ...

    def create(
        self,
        *,
        user_id: UUID,
        challenge_key: str,
        challenge_revision: int,
        title: str,
        domain: str,
        status: str,
        explicitly_accepted: bool,
        goal_id: Optional[UUID],
        linked_resource_id: Optional[str],
        linked_resource_type: Optional[str],
        linked_resource_revision: Optional[str],
        activities_state: list[dict[str, Any]],
        progress_completed: int,
        progress_total: int,
        accepted_at: Optional[datetime],
        withdrawn_at: Optional[datetime],
        idempotency_key: Optional[str],
    ) -> StyleChallengeRecord:
        ...

    def update(
        self,
        *,
        user_id: UUID,
        challenge_id: UUID,
        expected_version: int,
        status: Optional[str] = None,
        explicitly_accepted: Optional[bool] = None,
        activities_state: Optional[list[dict[str, Any]]] = None,
        progress_completed: Optional[int] = None,
        customer_confirmation_note: Optional[str] = None,
        accepted_at: Optional[datetime] = None,
        paused_at: Optional[datetime] = None,
        completed_at: Optional[datetime] = None,
        withdrawn_at: Optional[datetime] = None,
    ) -> Optional[StyleChallengeRecord]:
        ...


@dataclass(frozen=True)
class StyleRealWorldActionRecord:
    """Customer-reported real-world appearance action (H05.5-D)."""

    id: UUID
    user_id: UUID
    action_type: str
    title: str
    goal_id: Optional[UUID]
    challenge_id: Optional[UUID]
    decision_id: Optional[str]
    linked_resource_id: Optional[str]
    linked_resource_type: Optional[str]
    linked_resource_revision: Optional[str]
    occurred_on: Optional[date]
    date_precision: str
    approximate_period: Optional[str]
    explicitly_confirmed: bool
    source: str
    lifecycle_state: str
    correction_reason: Optional[str]
    corrected_at: Optional[datetime]
    withdrawn_at: Optional[datetime]
    recorded_at: datetime
    version: int
    idempotency_key: Optional[str]
    created_at: datetime
    updated_at: datetime


@runtime_checkable
class StyleRealWorldActionRepository(Protocol):
    """Owner-scoped real-world action persistence for H05.5-D."""

    def list_for_user(
        self, *, user_id: UUID, include_withdrawn: bool = True
    ) -> list[StyleRealWorldActionRecord]:
        ...

    def get_for_user(
        self, *, user_id: UUID, action_id: UUID, for_update: bool = False
    ) -> Optional[StyleRealWorldActionRecord]:
        ...

    def get_by_idempotency_key(
        self, *, user_id: UUID, idempotency_key: str
    ) -> Optional[StyleRealWorldActionRecord]:
        ...

    def create(
        self,
        *,
        user_id: UUID,
        action_type: str,
        title: str,
        goal_id: Optional[UUID],
        challenge_id: Optional[UUID],
        decision_id: Optional[str],
        linked_resource_id: Optional[str],
        linked_resource_type: Optional[str],
        linked_resource_revision: Optional[str],
        occurred_on: Optional[date],
        date_precision: str,
        approximate_period: Optional[str],
        explicitly_confirmed: bool,
        source: str,
        idempotency_key: Optional[str],
    ) -> StyleRealWorldActionRecord:
        ...

    def update(
        self,
        *,
        user_id: UUID,
        action_id: UUID,
        expected_version: int,
        title: Optional[str] = None,
        occurred_on: Optional[date] = None,
        date_precision: Optional[str] = None,
        approximate_period: Optional[str] = None,
        clear_occurred_on: bool = False,
        lifecycle_state: Optional[str] = None,
        correction_reason: Optional[str] = None,
        corrected_at: Optional[datetime] = None,
        withdrawn_at: Optional[datetime] = None,
    ) -> Optional[StyleRealWorldActionRecord]:
        ...


@dataclass(frozen=True)
class StyleOutcomeRecordData:
    """Voluntary customer-reported outcome associated with an action (H05.5-D)."""

    id: UUID
    user_id: UUID
    action_id: UUID
    outcome: str
    feedback_note: Optional[str]
    purpose: str
    provenance: str
    lifecycle_state: str
    correction_reason: Optional[str]
    corrected_at: Optional[datetime]
    withdrawn_at: Optional[datetime]
    recorded_at: datetime
    version: int
    idempotency_key: Optional[str]
    created_at: datetime
    updated_at: datetime


@runtime_checkable
class StyleOutcomeRepository(Protocol):
    """Owner-scoped outcome reflection persistence for H05.5-D."""

    def list_for_user(self, *, user_id: UUID) -> list[StyleOutcomeRecordData]:
        ...

    def get_for_user(
        self, *, user_id: UUID, outcome_id: UUID, for_update: bool = False
    ) -> Optional[StyleOutcomeRecordData]:
        ...

    def get_active_for_action(
        self, *, user_id: UUID, action_id: UUID
    ) -> Optional[StyleOutcomeRecordData]:
        ...

    def get_by_idempotency_key(
        self, *, user_id: UUID, idempotency_key: str
    ) -> Optional[StyleOutcomeRecordData]:
        ...

    def create(
        self,
        *,
        user_id: UUID,
        action_id: UUID,
        outcome: str,
        feedback_note: Optional[str],
        purpose: str,
        provenance: str,
        idempotency_key: Optional[str],
    ) -> StyleOutcomeRecordData:
        ...

    def update(
        self,
        *,
        user_id: UUID,
        outcome_id: UUID,
        expected_version: int,
        outcome: Optional[str] = None,
        feedback_note: Optional[str] = None,
        lifecycle_state: Optional[str] = None,
        correction_reason: Optional[str] = None,
        corrected_at: Optional[datetime] = None,
        withdrawn_at: Optional[datetime] = None,
    ) -> Optional[StyleOutcomeRecordData]:
        ...




