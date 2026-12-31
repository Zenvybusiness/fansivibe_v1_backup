"""SQLAlchemy repository implementations (Persistence adapters).

All reads are owner-scoped (`user_id`) — OW-1. `complete` uses the server-side
`complete_analysis_run` function (TRX-5 write-once guard).
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime, time, timedelta, timezone
import hashlib
import json
from typing import Any, Callable, Literal, Optional, Sequence
from uuid import UUID, uuid4

from sqlalchemy import Boolean, Float, Text, and_, cast, delete, func, or_, select, text, update
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from app.config.settings import get_settings
from app.domain.attribute_history import (
    ACCEPTED_HISTORY_RETENTION_DAYS,
    AttributeHistoryCollision, AttributeHistoryEvent, AttributeHistoryOperation,
    AttributeHistoryRecord, AttributeHistoryRunUnavailable,
    AttributeEventKind, AttributeHistoryEvidence, AttributeOutcome, ScalarHistoryDecision,
    build_attribute_history_events, history_evidence_from_facial,
)
from app.domain.style_scalars import STYLE_PROFILE_DB_KEYS
from app.domain.practical_constraints import BUDGET_KEYS, validate_budget
from app.api.errors import conflict, not_found
from app.domain.current_hair_beard import prepare_manual_patch
from app.domain.facial_profile import FacialAttributeEvidence, SharedFacialProfile
from app.domain.ports.repositories import (
    REFUNDED_TRYON_ERROR_CODES,
    AnalysisRunRecord,
    AnalysisRunSummary,
    AuthAccountRecord,
    AuthSessionRecord,
    CatalogProduct,
    CatalogProductRecord,
    FeedbackEventRecord,
    MediaAttentionRepository,
    ProductCandidateRepository,
    ProductFilterCriteria,
    ProductOfferRecord,
    ProductVariantRecord,
    SavedLookCoverage,
    SavedLookRecord,
    SearchInterestEvidence,
    StyleChallengeRecord,
    StyleOutcomeRecordData,
    StylePreparationTaskRecord,
    StyleRealWorldActionRecord,
    StyleRoutineCheckInRecord,
    StyleRoutineRecord,
    TryOnJobRecord,
    UserEventRecord,
    UserProfileRecord,
    VocabularyRecord,
    WardrobeInsightSummary,
    WardrobeItemRecord,
    WearEventRecord,
    WearGroupRecord,
    WearSummary,
    WeeklySnapshotRecord,
    scalar_attribute_provenance,
    scalar_observation_rejection,
)
from app.domain.services.media_attention import (
    ContributingRecordAssignment,
    MediaAttentionEvidence,
    MediaAttentionObservation,
)
from app.domain.services.normalization import NormalizedProduct
from app.domain.services.product_identity import (
    MATCH_EXACT,
    MATCH_VERIFIED,
    IdentityCandidates,
    IdentityDecision,
    resolve_identity,
)
from app.domain.services.search_interest import SearchInterestObservation
from app.domain.services.trends import ObservationEvidence
from app.infrastructure.db.models import (
    ActivityDays,
    AnalysisRuns,
    CollectionRun,
    EventType,
    FeedbackEvents,
    LearningSignals,
    Looks,
    MediaAttentionContributingRecord as MediaAttentionContributingRecordModel,
    MediaAttentionObservation as MediaAttentionObservationModel,
    Product,
    ProductObservation,
    ProductSourceMap,
    RawSourceRecord,
    SavedLooks,
    SearchInterestObservation as SearchInterestObservationModel,
    StyleChallenge as StyleChallengeModel,
    StyleJourneyWeeklySnapshots,
    StyleOutcomeRecord as StyleOutcomeModel,
    StylePreparationTask as StylePreparationTaskModel,
    StyleRealWorldAction as StyleRealWorldActionModel,
    StyleRoutine as StyleRoutineModel,
    StyleRoutineCheckIn as StyleRoutineCheckInModel,
    TryOnJobModel,
    UserEvent,
    UserSession,
    UserAttributeHistory,
    UserState,
    Users,
    WardrobeItems,
    WardrobeCategories,
    WardrobeWearEvents,
    WardrobeWearGroups,
    Colors,
    Materials,
    DiscoveryEvent,
    Retailer,
    ProductVariant,
    RetailerOffer,
    OfferPriceHistory,
)

_ENGINE_VERSION = "rules-v1"

# Reserved `products.attributes` key holding validated stable identifiers
# (e.g. ``{"gtin": "0004006381333931"}``). Fashion attributes live at the top
# level; this key is what the identity lookup queries.
_IDENTIFIERS_KEY = "identifiers"


def _canonical_uuid_string(value: object) -> Optional[str]:
    """Canonical lowercase UUID string, or None when unparseable.

    Saved-outfit `snapshot.selectedItemIds` entries are validated at save
    time, but legacy rows may hold anything — malformed entries are ignored
    by coverage, never fatal.
    """
    if not isinstance(value, str):
        return None
    try:
        return str(UUID(value))
    except (ValueError, TypeError):
        return None


def _worn_rank(instant: datetime | None, *, descending: bool) -> tuple[bool, float]:
    """Rank key for an optional last-worn instant (STEP 15.6).

    Ascending sort on the returned key orders instants oldest-first with
    never-worn (None) FIRST when `descending` is False (least-worn), and
    newest-first with never-worn LAST when True (most/recently-worn).
    Callers append the canonical item id string as the final tiebreak.
    """
    if instant is None:
        return (True, 0.0) if descending else (False, 0.0)
    stamp = instant.timestamp()
    return (False, -stamp) if descending else (True, stamp)


class AnalysisRunRepositorySQL:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(
        self,
        *,
        user_id: UUID,
        run_type: str,
        engine_version: str = _ENGINE_VERSION,
        input_media: Optional[dict] = None,
        knowledge_version: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> UUID:
        row = AnalysisRuns(
            user_id=user_id,
            run_type=run_type,
            status="pending",
            engine_version=engine_version,
            knowledge_version=knowledge_version,
            input_media=input_media,
            idempotency_key=idempotency_key,
        )
        try:
            self._session.add(row)
            self._session.commit()
            self._session.refresh(row)
            return row.id
        except IntegrityError:
            self._session.rollback()
            raise

    def get_for_user(self, *, user_id: UUID, run_id: UUID) -> Optional[AnalysisRunRecord]:
        row = self._session.execute(
            select(AnalysisRuns).where(
                AnalysisRuns.id == run_id, AnalysisRuns.user_id == user_id
            )
        ).scalar_one_or_none()
        if row is None:
            return None
        return self._to_record(row)

    def get_by_idempotency(
        self, *, user_id: UUID, idempotency_key: str
    ) -> Optional[AnalysisRunRecord]:
        row = self._session.execute(
            select(AnalysisRuns).where(
                AnalysisRuns.user_id == user_id,
                AnalysisRuns.idempotency_key == idempotency_key,
            )
        ).scalar_one_or_none()
        return self._to_record(row) if row else None

    def list_for_user(
        self, *, user_id: UUID, page: int, page_size: int
    ) -> tuple[list[AnalysisRunSummary], int]:
        base = select(AnalysisRuns).where(AnalysisRuns.user_id == user_id)
        total = self._session.execute(
            select(func.count()).select_from(base.subquery())
        ).scalar_one()
        rows = self._session.execute(
            base.order_by(AnalysisRuns.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).scalars()
        return [self._to_summary(r) for r in rows], total

    def complete(
        self, *, run_id: UUID, user_id: UUID, status: str, result: Optional[dict]
    ) -> bool:
        # STEP 11.13: `cast(..., JSONB)` so SQLAlchemy serializes the dict
        # client-side — psycopg3 cannot adapt a raw Python dict, which made
        # every live completion fail (TRX-5 write-once guard itself is
        # unchanged; the server function still receives jsonb).
        outcome = self._session.execute(
            select(
                func.complete_analysis_run(
                    run_id, user_id, status, cast(result, JSONB)
                )
            )
        ).scalar_one()
        self._session.commit()
        return bool(outcome)

    def fail(self, *, run_id: UUID, user_id: UUID, error: Optional[dict]) -> bool:
        """Mark a pending run `failed` with its frozen error body (TRX-5).

        Same STEP 11.13 JSONB cast as `complete` — the raw dict never reaches
        the driver unadapted.
        """
        outcome = self._session.execute(
            select(func.fail_analysis_run(run_id, user_id, cast(error, JSONB)))
        ).scalar_one()
        self._session.commit()
        return bool(outcome)

    @staticmethod
    def _to_record(row: AnalysisRuns) -> AnalysisRunRecord:
        return AnalysisRunRecord(
            id=row.id,
            run_type=row.run_type,
            status=row.status,
            engine_version=row.engine_version,
            created_at=row.created_at,
            completed_at=row.completed_at,
            input_media=row.input_media,
            result=row.result,
            error=row.error,
            knowledge_version=row.knowledge_version,
            idempotency_key=getattr(row, "idempotency_key", None),
        )

    @staticmethod
    def _to_summary(row: AnalysisRuns) -> AnalysisRunSummary:
        return AnalysisRunSummary(
            id=row.id,
            run_type=row.run_type,
            status=row.status,
            engine_version=row.engine_version,
            created_at=row.created_at,
            completed_at=row.completed_at,
            input_media=row.input_media,
            knowledge_version=getattr(row, "knowledge_version", None),
        )


class AttributeHistoryRepositorySQL:
    """Insert-only history. The caller owns commit and rollback."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def verified_analysis_operation(
        self, *, user_id: UUID, run_id: UUID
    ) -> AttributeHistoryOperation:
        # Hold the referenced row stable until the caller commits or rolls back.
        owner_run = self._session.scalar(
            select(AnalysisRuns.id)
            .where(AnalysisRuns.user_id == user_id, AnalysisRuns.id == run_id)
            .with_for_update(read=True, key_share=True)
        )
        if owner_run is None:
            raise AttributeHistoryRunUnavailable("analysis run unavailable for this owner")
        return AttributeHistoryOperation(key=owner_run, source_run_id=owner_run)

    def append(
        self, *, user_id: UUID, event: AttributeHistoryEvent
    ) -> tuple[AttributeHistoryRecord, bool]:
        table = UserAttributeHistory.__table__
        values = event.model_dump(exclude={"evidence"})
        values["evidence"] = (
            event.evidence.model_dump(mode="json", exclude_none=True)
            if event.evidence is not None else None
        )
        stmt = (
            pg_insert(table).values(user_id=user_id, **values)
            .on_conflict_do_nothing(constraint="uq_user_attribute_history_operation")
            .returning(*table.c)
        )
        inserted = self._session.execute(stmt).mappings().one_or_none()
        if inserted is not None:
            return self._record(inserted), True

        # A separate statement sees the committed winner of a concurrent
        # insertion at PostgreSQL READ COMMITTED.
        existing = self._session.execute(
            select(table).where(
                table.c.user_id == user_id,
                table.c.operation_key == event.operation_key,
                table.c.event_ordinal == event.event_ordinal,
            )
        ).mappings().one()
        differences = {key for key, value in values.items() if existing[key] != value}
        if differences == {"source_run_id"} and existing["source_run_id"] is None:
            if event.source_run_id is not None:
                self.verified_analysis_operation(user_id=user_id, run_id=event.source_run_id)
        if differences:
            raise AttributeHistoryCollision("operation and ordinal already contain different history")
        return self._record(existing), False

    def list_for_attribute(
        self, *, user_id: UUID, attribute_key: str, limit: int = 100
    ) -> list[AttributeHistoryRecord]:
        if attribute_key not in STYLE_PROFILE_DB_KEYS:
            raise ValueError("unsupported scalar attribute")
        if not 1 <= limit <= 100:
            raise ValueError("history limit must be between 1 and 100")
        table = UserAttributeHistory.__table__
        rows = self._session.execute(
            select(table).where(
                table.c.user_id == user_id, table.c.attribute_key == attribute_key,
            ).order_by(table.c.recorded_at.desc(), table.c.id.desc()).limit(limit)
        ).mappings()
        return [self._record(row) for row in rows]

    def list_for_owner(
        self,
        *,
        user_id: UUID,
        attribute_key: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[AttributeHistoryRecord]:
        if attribute_key is not None and attribute_key not in STYLE_PROFILE_DB_KEYS:
            raise ValueError("unsupported scalar attribute")
        if not 1 <= limit <= 100:
            raise ValueError("history limit must be between 1 and 100")
        if offset < 0:
            raise ValueError("history offset must be nonnegative")
        table = UserAttributeHistory.__table__
        conditions = [table.c.user_id == user_id]
        if attribute_key is not None:
            conditions.append(table.c.attribute_key == attribute_key)
        rows = self._session.execute(
            select(table)
            .where(*conditions)
            .order_by(table.c.recorded_at.desc(), table.c.id.desc())
            .offset(offset)
            .limit(limit)
        ).mappings()
        return [self._record(row) for row in rows]

    @staticmethod
    def _record(row) -> AttributeHistoryRecord:
        return AttributeHistoryRecord.model_validate_json(json.dumps(dict(row), default=str))

    def purge_expired_history(
        self,
        *,
        user_id: UUID,
        now: datetime,
        duration_days: int = ACCEPTED_HISTORY_RETENTION_DAYS,
    ) -> int:
        """Delete owner-scoped attribute history older than ``duration_days`` (POL-05).

        Never modifies ``UserState`` or user-saved content.
        """
        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("now must be timezone-aware")
        if duration_days <= 0:
            raise ValueError("duration_days must be positive")
        cutoff = now.astimezone(timezone.utc) - timedelta(days=duration_days)
        table = UserAttributeHistory.__table__
        result = self._session.execute(
            delete(table).where(table.c.user_id == user_id, table.c.recorded_at <= cutoff)
        )
        return int(getattr(result, "rowcount", 0) or 0)

    def erase_attribute_history(
        self,
        *,
        user_id: UUID,
        attribute_key: str,
        mode: Literal["history_only", "full_attribute"] = "history_only",
    ) -> int:
        """Permanently delete owner-scoped history for one scalar attribute (POL-04).

        ``history_only`` deletes history rows without modifying ``UserState``.
        ``full_attribute`` also removes the current scalar, its provenance, and
        any ``facial_profile`` face-shape subject while preserving unrelated data.
        """
        if attribute_key not in STYLE_PROFILE_DB_KEYS:
            raise ValueError("unsupported scalar attribute")
        if mode not in ("history_only", "full_attribute"):
            raise ValueError("unsupported erasure mode")
        table = UserAttributeHistory.__table__
        result = self._session.execute(
            delete(table).where(
                table.c.user_id == user_id,
                table.c.attribute_key == attribute_key,
            )
        )
        deleted_count = int(getattr(result, "rowcount", 0) or 0)
        if mode == "full_attribute":
            base_style = func.coalesce(UserState.style_profile, cast({}, JSONB))
            style_expr = base_style.op("#-")(cast([attribute_key], ARRAY(Text))).op("#-")(
                cast([f"_provenance_{attribute_key}"], ARRAY(Text))
            )
            if attribute_key == "face_shape":
                style_expr = UserStateRepositorySQL._without_facial_shape(style_expr)
            self._session.execute(
                update(UserState)
                .where(UserState.user_id == user_id)
                .values(
                    style_profile=style_expr,
                    version=UserState.version + 1,
                    updated_at=func.now(),
                )
            )
        return deleted_count


class UserStateRepositorySQL:
    def __init__(self, session: Session) -> None:
        self._session = session

    @property
    def records_attribute_history(self) -> bool:
        return get_settings().attribute_history_enabled

    def _require_unused_history_operation(self, user_id: UUID, operation: AttributeHistoryOperation) -> None:
        # Analysis API replays return the prior run before this write boundary.
        # An attempted second application must not adjudicate against newer state.
        exists = self._session.scalar(select(
            select(UserAttributeHistory.id).where(
                UserAttributeHistory.user_id == user_id,
                UserAttributeHistory.operation_key == operation.key,
            ).exists()
        ))
        if exists:
            raise AttributeHistoryCollision("history operation already applied")

    def _append_accepted_history(
        self, user_id: UUID, operation: AttributeHistoryOperation,
        kind: AttributeEventKind | dict[str, AttributeEventKind],
        before: tuple[int, dict], candidates: dict[str, str | None],
        evidence: dict[str, AttributeHistoryEvidence],
    ) -> None:
        version, previous = before
        after_version, updated = self._lock_style_profile(user_id)
        decisions = [
            ScalarHistoryDecision(
                attribute_key=key,
                event_kind=(
                    AttributeEventKind.CLEAR
                    if candidate is None
                    else (kind[key] if isinstance(kind, dict) else kind)
                ),
                outcome=AttributeOutcome.ACCEPTED,
                previous_value=previous.get(key),
                candidate_value=candidate,
                accepted_value=updated.get(key),
                profile_version_before=version,
                profile_version_after=after_version,
                evidence=evidence.get(key),
            )
            for key, candidate in candidates.items()
        ]
        history = AttributeHistoryRepositorySQL(self._session)
        for event in build_attribute_history_events(operation, decisions):
            history.append(user_id=user_id, event=event)

    def get_style_profile(self, *, user_id: UUID) -> Optional[dict]:
        row = self._session.execute(
            select(UserState.style_profile).where(UserState.user_id == user_id)
        ).scalar_one_or_none()
        return row or None

    def _lock_style_profile(self, user_id: UUID):
        return self._session.execute(
            select(UserState.version, UserState.style_profile)
            .where(UserState.user_id == user_id)
            .with_for_update()
        ).one_or_none()

    def apply_attribute_action(
        self,
        *,
        user_id: UUID,
        attribute: str,
        operation: AttributeHistoryOperation,
        kind: AttributeEventKind,
        prepare: Callable[[int, dict], tuple[dict, AttributeHistoryEvidence] | None],
    ) -> UserProfileRecord | None:
        try:
            before = self._lock_style_profile(user_id)
            if before is None:
                self._session.rollback()
                return None
            version, style = before
            change = prepare(version, style)
            if change is not None:
                patch, evidence = change
                record_history = self.records_attribute_history
                if record_history:
                    self._require_unused_history_operation(user_id, operation)
                result = self._session.execute(
                    update(UserState)
                    .where(UserState.user_id == user_id, UserState.version == version)
                    .values(
                        style_profile=UserState.style_profile.op("||")(cast(patch, JSONB)),
                        version=UserState.version + 1,
                        updated_at=func.now(),
                    )
                )
                if result.rowcount != 1:
                    raise RuntimeError("locked profile update did not affect one owner row")
                if record_history:
                    self._append_accepted_history(
                        user_id, operation, kind, before,
                        {attribute: patch[attribute]}, {attribute: evidence},
                    )
            record = self.get_profile(user_id=user_id)
            self._session.commit()
            return record
        except Exception:
            self._session.rollback()
            raise

    def reconcile_facial_profile(
        self,
        *,
        user_id: UUID,
        reconcile: Callable[[dict], tuple[str | None, dict] | None],
        source_run_id: str | None = None,
        scalar_observations: dict[str, str] | None = None,
        observation_source: str | None = None,
        reprocessing_operation: AttributeHistoryOperation | None = None,
    ) -> dict | None:
        """Apply a prepared facial operation to the latest owner row."""
        with self._session.begin_nested() as boundary:
            row = self._lock_style_profile(user_id)
            if row is None:
                boundary.rollback()
                return None
            version, style = row
            if self.records_attribute_history and source_run_id is not None:
                operation = AttributeHistoryRepositorySQL(self._session).verified_analysis_operation(
                    user_id=user_id, run_id=UUID(source_run_id)
                )
                self._require_unused_history_operation(user_id, operation)
            update_values = reconcile(style)
            if update_values is None:
                boundary.rollback()
                return style
            face_shape, facial_profile = update_values
            observations = dict(scalar_observations or {})
            observation_face_shape = observations.pop("face_shape", None)
            effective_face_shape = face_shape if face_shape is not None else observation_face_shape
            if not self.update_style_profile(
                user_id=user_id,
                face_shape=effective_face_shape,
                facial_profile=facial_profile,
                source_run_id=source_run_id,
                expected_version=version,
                source=observation_source,
                _history_operation=reprocessing_operation,
                _history_kind=AttributeEventKind.REPROCESSING if reprocessing_operation else None,
                **observations,
            ):
                boundary.rollback()
                return None
        return self.get_style_profile(user_id=user_id)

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
        _history_operation: AttributeHistoryOperation | None = None,
        _history_kind: AttributeEventKind | None = None,
    ) -> bool:
        """Merge non-empty appearance fields against the latest locked owner row.

        Keep explicit version preconditions. Scalar retries can reconcile on
        a fresh base, but a stale facial replacement is never replayed.

        - Atomic update: uses the locked version in the SQL predicate and
          increments `version = version + 1`.
        - Provenance: creates field-level provenance under top-level `_provenance_{attr}` keys
          capturing source, run ID, confidence, timestamps, and confirmation status.
        - Backward compatibility: preserves legacy scalar fields at the root of `style_profile`
          so ProfileView and readers continue to operate without schema migration.
        - Protection of user truth: if `confirmed_by_user` is False, preserves existing user-confirmed
          attributes and prevents lower-confidence AI observations from overwriting higher-confidence ones.
        - Bounded retries: if `max_retries > 0` and a version conflict occurs, reloads latest state
          and reapplies ONLY the intended field changes (never a stale whole snapshot).

        Returns True on success, False if version precondition failed (409 Conflict).
        """
        # 1. Filter non-empty intended attributes
        target_attrs: dict[str, str] = {}
        for key, val in (
            ("face_shape", face_shape),
            ("skin_tone", skin_tone),
            ("body_type", body_type),
            ("style_type", style_type),
        ):
            if val is not None and isinstance(val, str) and val.strip() != "":
                target_attrs[key] = val.strip()

        has_source_run_id = (
            source_run_id is not None
            and isinstance(source_run_id, (str, UUID))
            and str(source_run_id).strip() != ""
        )

        has_facial_profile = isinstance(facial_profile, dict) and bool(facial_profile)

        if not target_attrs and not has_source_run_id and not has_facial_profile:
            return True

        if face_shape_evidence is None and has_facial_profile and "face_shape" in target_attrs:
            face_shape_evidence = SharedFacialProfile.from_dict(facial_profile).face_shape
        if (
            face_shape_evidence is not None
            and (
                not face_shape_evidence.is_usable()
                or face_shape_evidence.value != target_attrs.get("face_shape")
            )
        ):
            face_shape_evidence = None

        authoritative = confirmed_by_user or source == "user"

        def eligible_fields(profile: dict[str, Any]) -> dict[str, str]:
            fields = {}
            for key, value in target_attrs.items():
                incoming_confidence = (
                    face_shape_evidence.confidence
                    if key == "face_shape" and face_shape_evidence is not None
                    else confidence
                )
                if scalar_observation_rejection(profile, key, incoming_confidence) is None:
                    fields[key] = value
            return fields

        current_expected_version = expected_version
        current_candidate_fields = dict(target_attrs)
        attempts = 0

        locked_style = None
        operation = None
        history_kind = _history_kind or AttributeEventKind.OBSERVATION
        if authoritative:
            history_kind = (
                AttributeEventKind.CONFIRMATION if confirmed_by_user else AttributeEventKind.SUBMISSION
            )
        # A savepoint releases the lock on a no-op or error without committing
        # the caller's transaction. Successful writes keep their existing commit.
        boundary = self._session.begin_nested() if isinstance(self._session, Session) else None
        try:
            # Recording sessions exercise the generated UPDATE without a stored row.
            if boundary is not None:
                row = self._lock_style_profile(user_id)
                if row is None:
                    return False
                version, locked_style = row
                if has_source_run_id and not authoritative:
                    from app.infrastructure.db.assessment_removal import REMOVED_RUNS
                    preferences = self._read_budget_preferences(user_id)
                    if str(source_run_id) in (preferences.get(REMOVED_RUNS) or []):
                        return False
                if (
                    has_facial_profile and expected_version is None
                    and isinstance(locked_style.get("facial_profile"), dict)
                ):
                    # Existing shared evidence must be updated against a known base.
                    return False
                if expected_version is not None and expected_version != version:
                    # A replacement snapshot cannot be safely replayed on another base.
                    if max_retries <= 0 or has_facial_profile:
                        return False
                current_expected_version = version
                if not authoritative:
                    current_candidate_fields = eligible_fields(locked_style)
            elif target_attrs and not authoritative and type(self._session).__name__ != "_RecordingSession":
                result = self._session.execute(
                    select(UserState.style_profile).where(UserState.user_id == user_id)
                )
                if result is not None and hasattr(result, "scalar_one_or_none"):
                    current_candidate_fields = eligible_fields(result.scalar_one_or_none() or {})

            if self.records_attribute_history and target_attrs:
                if boundary is None:
                    raise RuntimeError("history recording requires a locked database session")
                if has_source_run_id:
                    operation = AttributeHistoryRepositorySQL(self._session).verified_analysis_operation(
                        user_id=user_id, run_id=UUID(str(source_run_id))
                    )
                elif _history_operation is not None:
                    operation = _history_operation
                elif authoritative:
                    operation = AttributeHistoryOperation(key=uuid4())
                else:
                    raise ValueError("analysis history requires a verified run")
                self._require_unused_history_operation(user_id, operation)

            if not current_candidate_fields and not has_source_run_id and not has_facial_profile:
                return True

            while True:
                # 2. Build scalar patch
                patch: dict[str, Any] = {}
                for k, val in current_candidate_fields.items():
                    patch[k] = val
                if has_source_run_id:
                    patch["source_run_id"] = str(source_run_id)
                if has_facial_profile:
                    patch["facial_profile"] = self._compatible_facial_profile(
                        facial_profile,
                        locked_style=locked_style,
                        proposed_scalar=target_attrs.get("face_shape"),
                        accepted_scalar=current_candidate_fields.get("face_shape"),
                        confirmed_by_user=confirmed_by_user,
                    )

                # 3. Build field-level provenance patch
                now_iso = datetime.now(timezone.utc).isoformat()
                for k, val in current_candidate_fields.items():
                    evidence = face_shape_evidence if k == "face_shape" else None
                    provenance = {
                        "value": val,
                        "source": evidence.source if evidence else (
                            source or ("user" if confirmed_by_user else "vision")
                        ),
                        "source_run_id": (
                            evidence.source_run_id or (
                                str(source_run_id) if has_source_run_id else None
                            )
                            if evidence else str(source_run_id) if has_source_run_id else None
                        ),
                        "confidence": evidence.confidence if evidence else confidence,
                        "observed_at": evidence.analysis_timestamp if evidence else now_iso,
                        "confirmed_by_user": confirmed_by_user,
                        "confirmed_at": now_iso if confirmed_by_user else None,
                    }
                    if evidence:
                        provenance["status"] = evidence.status
                        if evidence.model_version is not None:
                            provenance["model_version"] = evidence.model_version
                        if evidence.algorithm_version is not None:
                            provenance["algorithm_version"] = evidence.algorithm_version
                        if evidence.limitations:
                            provenance["limitations"] = list(evidence.limitations)
                    elif source == "development-hash":
                        provenance["status"] = "inferred"
                    patch[f"_provenance_{k}"] = provenance

                # 4. Formulate atomic CAS update
                conditions = [UserState.user_id == user_id]
                if current_expected_version is not None:
                    conditions.append(UserState.version == current_expected_version)

                merged_style = func.coalesce(
                    UserState.style_profile, cast({}, JSONB)
                ).op("||")(cast(patch, JSONB))
                if (
                    "face_shape" in current_candidate_fields and not has_facial_profile
                    and (authoritative or (
                        locked_style is not None
                        and current_candidate_fields["face_shape"] != locked_style.get("face_shape")
                    ))
                ):
                    merged_style = self._without_facial_shape(merged_style)
                stmt = (
                    update(UserState)
                    .where(*conditions)
                    .values(
                        style_profile=merged_style,
                        version=UserState.version + 1,
                        updated_at=func.now(),
                    )
                )

                result = self._session.execute(stmt)
                rowcount = getattr(result, "rowcount", 1) if result is not None else 1

                if rowcount > 0:
                    if operation is not None and current_candidate_fields:
                        typed_evidence = {}
                        for key, value in current_candidate_fields.items():
                            if key == "face_shape" and face_shape_evidence is not None:
                                typed_evidence[key] = history_evidence_from_facial(face_shape_evidence)
                            elif authoritative:
                                stamp = datetime.fromisoformat(now_iso)
                                typed_evidence[key] = AttributeHistoryEvidence(
                                    source="user", observed_at=stamp, confirmed_by_user=confirmed_by_user,
                                    confirmed_at=stamp if confirmed_by_user else None,
                                )
                            else:
                                typed_evidence[key] = history_evidence_from_facial(FacialAttributeEvidence(
                                    value=value, source=source or "vision", confidence=confidence,
                                    status="inferred" if source == "development-hash" else "estimated",
                                ))
                        self._append_accepted_history(
                            user_id, operation, history_kind, (version, locked_style),
                            current_candidate_fields, typed_evidence,
                        )
                    self._session.commit()
                    return True

                # If rowcount == 0, expected_version did not match (or user_id row absent)
                attempts += 1
                if boundary is not None or attempts > max_retries or has_facial_profile:
                    # Bounded retries exhausted or max_retries == 0
                    return False

                # Reload latest state and reapply ONLY intended field changes
                fresh_row = None
                try:
                    fresh_row = self._session.execute(
                        select(UserState.version, UserState.style_profile).where(UserState.user_id == user_id)
                    ).one_or_none()
                except Exception:
                    fresh_row = None

                if fresh_row is None:
                    return False

                fresh_version, fresh_profile = fresh_row[0], (fresh_row[1] or {})
                current_expected_version = fresh_version

                if not authoritative:
                    current_candidate_fields = eligible_fields(fresh_profile)
                    if not current_candidate_fields and not has_source_run_id and not has_facial_profile:
                        return True
        finally:
            if boundary is not None and boundary.is_active:
                boundary.rollback()

    @staticmethod
    def _compatible_facial_profile(
        facial_profile: dict,
        *,
        locked_style: dict | None,
        proposed_scalar: str | None,
        accepted_scalar: str | None,
        confirmed_by_user: bool,
    ) -> dict:
        result = dict(facial_profile)
        if locked_style is None:
            return result
        proposed = SharedFacialProfile.from_dict(facial_profile).face_shape
        previous = SharedFacialProfile.from_dict(locked_style.get("facial_profile")).face_shape
        if accepted_scalar is not None and proposed.value != accepted_scalar:
            active = FacialAttributeEvidence()
        elif accepted_scalar is not None and confirmed_by_user:
            active = replace(proposed, confirmed_by_user=True, status="confirmed")
        elif accepted_scalar is None and (proposed_scalar is not None or proposed.is_usable()):
            active = previous
        else:
            return result
        if active != proposed:
            subjects = result.get("subjects")
            if isinstance(subjects, dict):
                result["subjects"] = {**subjects, "face_shape": active.to_dict()}
            else:
                result["face_shape"] = active.to_dict()
        return result

    def get_attribute_provenance(
        self, style_profile: dict[str, Any], attribute: str
    ) -> Optional[dict[str, Any]]:
        return scalar_attribute_provenance(style_profile, attribute)

    @staticmethod
    def _without_facial_shape(style_expr):
        # SharedFacialProfile can also read older flat subject dictionaries.
        return style_expr.op("#-")(
            cast(["facial_profile", "subjects", "face_shape"], ARRAY(Text))
        ).op("#-")(
            cast(["facial_profile", "face_shape"], ARRAY(Text))
        )

    def get_profile(self, *, user_id: UUID) -> Optional[UserProfileRecord]:
        row = self._session.execute(
            select(Users, UserState)
            .join(UserState, UserState.user_id == Users.id)
            .where(UserState.user_id == user_id)
            .execution_options(populate_existing=True)
        ).one_or_none()
        if row is None:
            return None
        user, state = row
        raw_prefs = dict(state.preferences or {})
        settings = raw_prefs.pop("settings", {})
        if not isinstance(settings, dict):
            settings = {}
        return UserProfileRecord(
            user_id=user.id,
            display_name=user.display_name,
            style_profile=state.style_profile or {},
            preferences=raw_prefs,
            settings=settings,
            flags=state.flags or {},
            version=state.version,
        )

    def get_profile_for_update(self, *, user_id: UUID) -> Optional[UserProfileRecord]:
        if self._lock_style_profile(user_id) is None:
            return None
        return self.get_profile(user_id=user_id)

    def update_preferences(self, *, user_id: UUID, preferences: dict) -> None:
        """Merge a JSONB patch into `user_state.preferences` (STEP 11.6).

        Uses PostgreSQL `||` concatenation (`existing || patch`) so sibling
        keys survive — the object is never wholesale replaced. The write is
        owner-scoped to the authenticated `user_id` row (OW-1); when no such
        row exists the statement matches nothing (callers surface 404 via
        `get_profile`). `style_profile` (TRX-6) is untouched.
        """
        if BUDGET_KEYS & preferences.keys():
            self.update_profile(user_id=user_id, preferences=preferences)
            return
        self._session.execute(
            update(UserState)
            .where(UserState.user_id == user_id)
            .values(
                preferences=UserState.preferences.op("||")(
                    cast(preferences, JSONB)
                )
            )
        )
        self._session.commit()

    def update_settings(self, *, user_id: UUID, settings: dict) -> None:
        """Merge a partial JSONB patch into `user_state.preferences['settings']`.

        Uses atomic PostgreSQL `jsonb_set` so sibling keys and unrelated
        settings survive — neither `preferences` nor `settings` is ever
        wholesale replaced. Owner-scoped (OW-1).
        """
        if not settings or not isinstance(settings, dict):
            return

        stmt = (
            update(UserState)
            .where(UserState.user_id == user_id)
            .values(
                preferences=func.jsonb_set(
                    func.coalesce(UserState.preferences, cast({}, JSONB)),
                    text("'{settings}'"),
                    func.coalesce(
                        UserState.preferences.op("->")("settings"),
                        cast({}, JSONB),
                    ).op("||")(cast(settings, JSONB)),
                    True,
                )
            )
        )
        self._session.execute(stmt)
        self._session.commit()

    def update_profile(
        self,
        *,
        user_id: UUID,
        style_profile: Optional[dict] = None,
        preferences: Optional[dict] = None,
        settings: Optional[dict] = None,
        current_appearance: Optional[dict] = None,
        expected_version: int | None = None,
        accepted_evidence: Optional[dict] = None,
        review_confirmed_beard_clear: bool | None = None,
    ) -> bool:
        ordinary_scalars = STYLE_PROFILE_DB_KEYS.keys() & (style_profile or {}).keys()
        budget_write = BUDGET_KEYS & (preferences or {}).keys()
        if ordinary_scalars or current_appearance or expected_version is not None or budget_write:
            try:
                row = self._lock_style_profile(user_id)
                if row is None:
                    self._session.rollback()
                    return False
                version, current = row
                if expected_version is not None and version != expected_version:
                    raise conflict("stale_profile")
                if budget_write:
                    validate_budget(self._read_budget_preferences(user_id), preferences or {})
                current = current or {}
                ordinary_patch = dict(style_profile or {})
                for key in ordinary_scalars:
                    if ordinary_patch[key] is not None and ordinary_patch[key] == current.get(key):
                        ordinary_patch.pop(key)
                        ordinary_patch.pop(f"_provenance_{key}", None)
                style_profile = {
                    **ordinary_patch,
                    **prepare_manual_patch(
                        current, current_appearance or {},
                        accepted_evidence=accepted_evidence,
                        review_confirmed_beard_clear=review_confirmed_beard_clear,
                    ),
                }
                updated = self._update_profile_json(
                    user_id=user_id, style_profile=style_profile,
                    preferences=preferences, settings=settings, commit=False,
                )
                self._session.commit()
                return updated
            except Exception:
                self._session.rollback()
                raise
        return self._update_profile_json(
            user_id=user_id, style_profile=style_profile,
            preferences=preferences, settings=settings,
        )

    def _read_budget_preferences(self, user_id: UUID) -> dict:
        # Select the JSON column directly after acquiring the owner row lock.
        return self._session.scalar(
            select(UserState.preferences).where(UserState.user_id == user_id)
        ) or {}

    def _update_profile_json(
        self, *, user_id: UUID, style_profile: Optional[dict],
        preferences: Optional[dict], settings: Optional[dict], commit: bool = True,
        record_history: bool = True,
    ) -> bool:
        style_patch = dict(style_profile or {})
        preferences_patch = dict(preferences or {})
        settings_patch = dict(settings or {})
        clear_settings = settings_patch.pop("__clear__", False) is True

        style_values = {
            key: value for key, value in style_patch.items() if value is not None
        }
        preference_values = {
            key: value for key, value in preferences_patch.items() if value is not None
        }
        if not (
            style_patch
            or preferences_patch
            or settings_patch
            or clear_settings
        ):
            return True

        base_style = func.coalesce(UserState.style_profile, cast({}, JSONB))
        base_preferences = func.coalesce(UserState.preferences, cast({}, JSONB))
        style_expr = (
            base_style.op("||")(cast(style_values, JSONB)) if style_values else base_style
        )
        for key in (key for key, value in style_patch.items() if value is None):
            style_expr = style_expr.op("#-")(cast([key], ARRAY(Text)))

        if "face_shape" in style_patch:
            # A correction or clear supersedes the old face-shape subject only.
            style_expr = self._without_facial_shape(style_expr)

        preferences_expr = (
            base_preferences.op("||")(cast(preference_values, JSONB))
            if preference_values
            else base_preferences
        )
        for key in (key for key, value in preferences_patch.items() if value is None):
            preferences_expr = preferences_expr.op("#-")(cast([key], ARRAY(Text)))

        if clear_settings or settings_patch:
            settings_expr = cast({}, JSONB) if clear_settings else (
                func.coalesce(
                    base_preferences.op("->")("settings"), cast({}, JSONB)
                ).op("||")(cast(settings_patch, JSONB))
            )
            preferences_expr = func.jsonb_set(
                preferences_expr,
                text("'{settings}'"),
                settings_expr,
                True,
            )

        changed = or_(
            style_expr != func.coalesce(UserState.style_profile, cast({}, JSONB)),
            preferences_expr
            != func.coalesce(UserState.preferences, cast({}, JSONB)),
        )
        stmt = (
            update(UserState)
            .where(UserState.user_id == user_id, changed)
            .values(
                style_profile=style_expr,
                preferences=preferences_expr,
                version=UserState.version + 1,
                updated_at=func.now(),
            )
        )
        candidates = {
            key: value for key, value in style_patch.items() if key in STYLE_PROFILE_DB_KEYS
        } if record_history and self.records_attribute_history else {}
        operation = AttributeHistoryOperation(key=uuid4()) if candidates else None
        try:
            before = self._lock_style_profile(user_id) if operation else None
            result = self._session.execute(stmt)
            rowcount = getattr(result, "rowcount", 1) if result is not None else 1
            if rowcount == 0:
                # The changed guard also excludes existing rows with identical values.
                owner_row = select(UserState.user_id).where(UserState.user_id == user_id)
                row_exists = self._session.scalar(select(owner_row.exists()))
            else:
                row_exists = rowcount > 0
            if rowcount > 0 and operation is not None and before is not None:
                evidence = {}
                kinds: dict[str, AttributeEventKind] = {}
                for key, value in candidates.items():
                    if value is not None:
                        prov = style_patch.get(f"_provenance_{key}") or {}
                        observed = prov.get("observed_at")
                        analyzed = prov.get("analysis_timestamp")
                        source = prov.get("source") or "user"
                        kinds[key] = (
                            AttributeEventKind.SUBMISSION
                            if source == "user"
                            else AttributeEventKind.OBSERVATION
                        )
                        evidence[key] = AttributeHistoryEvidence(
                            source=source,
                            status=prov.get("status"),
                            confirmed_by_user=bool(prov.get("confirmed_by_user", False)),
                            observed_at=datetime.fromisoformat(observed) if isinstance(observed, str) else None,
                            analysis_timestamp=datetime.fromisoformat(analyzed) if isinstance(analyzed, str) else None,
                            model_version=prov.get("model_version"),
                            algorithm_version=prov.get("algorithm_version"),
                            evidence_quality=prov.get("evidence_quality"),
                        )
                self._append_accepted_history(
                    user_id, operation, kinds, before, candidates, evidence
                )
            if commit:
                self._session.commit()
            return bool(row_exists)
        except Exception:
            rollback = getattr(self._session, "rollback", None)
            if commit and callable(rollback):
                rollback()
            raise


class SavedLookRepositorySQL:
    def __init__(self, session: Session) -> None:
        self._session = session

    def commit(self) -> None:
        self._session.commit()

    def rollback(self) -> None:
        self._session.rollback()

    def lock_idempotency(self, *, user_id: UUID, idempotency_key: str) -> None:
        # Serialize saves for this owner and key until commit or rollback.
        self._session.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
            {"key": f"saved-look:{user_id}:{idempotency_key}"},
        )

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
    ) -> SavedLookRecord:
        if source_run_id is not None:
            owned_run = self._session.scalar(
                select(AnalysisRuns.id)
                .where(AnalysisRuns.id == source_run_id, AnalysisRuns.user_id == user_id)
                .with_for_update(read=True, key_share=True)
            )
            if owned_run is None:
                raise not_found()
        row = SavedLooks(
            user_id=user_id,
            look_id=look_id,
            title=title,
            source_context=source_context,
            snapshot=snapshot,
            idempotency_key=idempotency_key,
            source_run_id=source_run_id,
        )
        self._session.add(row)
        self._session.flush()
        return self._to_record(row)

    def get_for_user(self, *, user_id: UUID, saved_look_id: UUID) -> Optional[SavedLookRecord]:
        row = self._session.execute(
            select(SavedLooks).where(
                SavedLooks.id == saved_look_id, SavedLooks.user_id == user_id
            )
        ).scalar_one_or_none()
        return self._to_record(row) if row else None

    def get_by_idempotency(
        self, *, user_id: UUID, idempotency_key: str
    ) -> Optional[SavedLookRecord]:
        row = self._session.execute(
            select(SavedLooks).where(
                SavedLooks.user_id == user_id,
                SavedLooks.idempotency_key == idempotency_key,
            )
        ).scalar_one_or_none()
        return self._to_record(row) if row else None

    def list_for_user(
        self, *, user_id: UUID, page: int, page_size: int
    ) -> tuple[list[SavedLookRecord], int]:
        base = select(SavedLooks).where(SavedLooks.user_id == user_id)
        total = self._session.execute(
            select(func.count()).select_from(base.subquery())
        ).scalar_one()
        rows = self._session.execute(
            base.order_by(SavedLooks.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).scalars()
        return [self._to_record(r) for r in rows], total

    def count_for_user(self, *, user_id: UUID) -> int:
        row = self._session.execute(
            select(func.count())
            .select_from(SavedLooks)
            .where(SavedLooks.user_id == user_id)
        ).scalar_one()
        return int(row) if row is not None else 0

    def get_outfit_coverage(self, *, user_id: UUID) -> SavedLookCoverage:

        """Deterministic saved-outfit coverage facts for one owner (W-7/UC-14).

        Read-only: selects only the `snapshot` column of the owner's
        `source_context == "outfit"` rows (id order, so iteration is
        stable), canonicalizes `snapshot.selectedItemIds` defensively, and
        resolves survivors against the owner's current `wardrobe_items` in
        one owner-scoped query. Hairstyle/grooming/legacy rows never
        contribute; malformed entries and stale (deleted) IDs are ignored,
        never fatal — so the insight endpoint cannot 500 on old data.
        """
        snapshots = self._session.execute(
            select(SavedLooks.snapshot)
            .where(
                SavedLooks.user_id == user_id,
                SavedLooks.source_context == "outfit",
            )
            .order_by(SavedLooks.id)
        ).scalars().all()
        referenced: set[str] = set()
        for snapshot in snapshots:
            if not isinstance(snapshot, dict):
                continue
            raw_ids = snapshot.get("selectedItemIds")
            if not isinstance(raw_ids, list):
                continue
            for raw in raw_ids:
                canonical = _canonical_uuid_string(raw)
                if canonical is not None:
                    referenced.add(canonical)
        represented_ids: set[str] = set()
        represented_categories: dict[str, int] = {}
        if referenced:
            rows = self._session.execute(
                select(WardrobeItems.id, WardrobeItems.category_id).where(
                    WardrobeItems.user_id == user_id,
                    WardrobeItems.id.in_(
                        [UUID(value) for value in sorted(referenced)]
                    ),
                )
            ).all()
            for item_id, category_id in rows:
                represented_ids.add(str(item_id))
                represented_categories[category_id] = (
                    represented_categories.get(category_id, 0) + 1
                )
        return SavedLookCoverage(
            saved_outfit_count=len(snapshots),
            represented_item_ids=frozenset(sorted(represented_ids)),
            represented_categories=dict(sorted(represented_categories.items())),
        )

    def delete(
        self, *, user_id: UUID, saved_look_id: UUID
    ) -> None:
        row = self._session.execute(
            select(SavedLooks).where(
                SavedLooks.id == saved_look_id, SavedLooks.user_id == user_id
            )
        ).scalar_one_or_none()
        if row is not None:
            self._session.delete(row)
            self._session.flush()

    @staticmethod
    def _to_record(row: SavedLooks) -> SavedLookRecord:
        return SavedLookRecord(
            id=row.id,
            look_id=row.look_id,
            title=row.title,
            source_context=row.source_context,
            snapshot=row.snapshot,
            source_run_id=row.source_run_id,
            created_at=row.created_at,
        )


class LearningSignalRepositorySQL:
    def __init__(self, session: Session) -> None:
        self._session = session

    def commit(self) -> None:
        self._session.commit()

    def rollback(self) -> None:
        self._session.rollback()

    def insert_look_saved(
        self,
        *,
        user_id: UUID,
        signal_type: str = "look_saved",
        label: str,
        context: Optional[dict],
    ) -> None:
        """Persist one learning-signal row with the requested type verbatim.

        Validity is enforced by the existing `signal_types` FK (`RESTRICT`):
        unknown codes raise on flush and store nothing — no new vocabulary
        source, no silent fallback. Owner scoping comes from the caller-supplied
        `user_id` (OW-1), matching every other repository here.
        """
        # Serialize permission changes and signal writes on the owner state row.
        from app.domain.learning_controls import LearningControls
        preferences = self._session.scalar(
            select(UserState.preferences).where(UserState.user_id == user_id).with_for_update()
        )
        if preferences is None or not LearningControls.from_preferences(preferences).enabled:
            return
        self._session.add(
            LearningSignals(
                user_id=user_id,
                signal_type=signal_type,
                label=label,
                context=context,
            )
        )
        self._session.flush()

    def list_recent_labels(self, *, user_id: UUID, limit: int) -> list[str]:
        """Newest-first owned signal labels (M10-B recents, DEC-020 §E).

        `occurred_at` desc with `id` desc as the deterministic tiebreak;
        at most `limit` rows, fewer when history is short, `[]` when
        empty. SELECT-only — label strings leave this method; type,
        context, and timestamps never do.
        """
        return list(
            self._session.execute(
                select(LearningSignals.label)
                .where(LearningSignals.user_id == user_id)
                .order_by(
                    LearningSignals.occurred_at.desc(),
                    LearningSignals.id.desc(),
                )
                .limit(limit)
            ).scalars()
        )

    def list_occurred_at_in_range(
        self,
        *,
        user_id: UUID,
        start_utc: datetime,
        end_utc: datetime,
    ) -> list[datetime]:
        """Return owner-scoped signal timestamps within [start_utc, end_utc)."""
        return list(
            self._session.execute(
                select(LearningSignals.occurred_at)
                .where(
                    LearningSignals.user_id == user_id,
                    LearningSignals.occurred_at >= start_utc,
                    LearningSignals.occurred_at < end_utc,
                )
                .order_by(LearningSignals.occurred_at.asc())
            ).scalars()
        )


class StyleJourneySnapshotRepositorySQL:
    """SQLAlchemy repository for immutable weekly Style Journey snapshots (SJ1)."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def commit(self) -> None:
        self._session.commit()

    def rollback(self) -> None:
        self._session.rollback()

    @staticmethod
    def _to_record(row: StyleJourneyWeeklySnapshots) -> WeeklySnapshotRecord:
        return WeeklySnapshotRecord(
            id=row.id,
            user_id=row.user_id,
            week_start=row.week_start,
            week_end=row.week_end,
            timezone=row.timezone,
            style_score=row.style_score,
            base_points=row.base_points,
            wardrobe_points=row.wardrobe_points,
            saved_points=row.saved_points,
            styled_days_count=row.styled_days_count,
            signals_count=row.signals_count,
            aggregation_policy=row.aggregation_policy,
            recorded_at=row.recorded_at,
        )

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
        stmt = (
            pg_insert(StyleJourneyWeeklySnapshots)
            .values(
                user_id=user_id,
                week_start=week_start,
                week_end=week_end,
                timezone=timezone_name,
                style_score=style_score,
                base_points=base_points,
                wardrobe_points=wardrobe_points,
                saved_points=saved_points,
                styled_days_count=styled_days_count,
                signals_count=signals_count,
                aggregation_policy=aggregation_policy,
            )
            .on_conflict_do_nothing(
                index_elements=["user_id", "week_start"],
            )
            .returning(StyleJourneyWeeklySnapshots)
        )
        inserted = self._session.execute(stmt).scalar_one_or_none()
        if inserted is not None:
            return self._to_record(inserted), True
        existing = self.get_for_week(user_id=user_id, week_start=week_start)
        assert existing is not None
        return existing, False

    def get_for_week(
        self, *, user_id: UUID, week_start: date
    ) -> Optional[WeeklySnapshotRecord]:
        row = self._session.execute(
            select(StyleJourneyWeeklySnapshots).where(
                StyleJourneyWeeklySnapshots.user_id == user_id,
                StyleJourneyWeeklySnapshots.week_start == week_start,
            )
        ).scalar_one_or_none()
        return self._to_record(row) if row is not None else None

    def list_for_user(
        self, *, user_id: UUID, limit: Optional[int] = None
    ) -> list[WeeklySnapshotRecord]:
        stmt = (
            select(StyleJourneyWeeklySnapshots)
            .where(StyleJourneyWeeklySnapshots.user_id == user_id)
            .order_by(StyleJourneyWeeklySnapshots.week_start.desc())
        )
        if limit is not None:
            stmt = stmt.limit(limit)
        rows = self._session.execute(stmt).scalars().all()
        return [self._to_record(row) for row in rows]


class ActivityDayRepositorySQL:
    """SQL streak-history adapter (E9, P1, M10-A).

    The upsert executes on the caller's session without committing: the
    owning use case's existing commit covers the signal INSERT and this
    upsert together (DEC-020 §F, same-commit rule). Owner scoping comes
    from the caller-supplied `user_id` (OW-1), matching every other
    repository here.
    """

    def __init__(self, session: Session) -> None:
        self._session = session

    def upsert_styled_day(self, *, user_id: UUID, day: date) -> None:
        """Mark the user's calendar day styled (idempotent per day).

        `ON CONFLICT (user_id, day) DO UPDATE styled=true`: a repeated
        same-day write keeps exactly one row and can never double-count
        the streak (BC-4). `summary` is never touched — NULL in M10 v1.
        """
        stmt = (
            pg_insert(ActivityDays)
            .values(user_id=user_id, day=day, styled=True)
            .on_conflict_do_update(
                index_elements=["user_id", "day"],
                set_={"styled": True},
            )
        )
        self._session.execute(stmt)

    def list_styled_days(self, *, user_id: UUID) -> list[date]:
        """Return the user's styled days in ascending order (owner-scoped)."""
        return list(
            self._session.execute(
                select(ActivityDays.day)
                .where(
                    ActivityDays.user_id == user_id,
                    ActivityDays.styled.is_(True),
                )
                .order_by(ActivityDays.day.asc())
            ).scalars()
        )


class WardrobeItemRepositorySQL:
    """SQLAlchemy repository implementation for wardrobe items (OW-1 owner-scoping)."""

    def __init__(self, session: Session) -> None:
        self._session = session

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
    ) -> tuple[list["WardrobeItemRecord"], int]:
        base = select(WardrobeItems).where(WardrobeItems.user_id == user_id)
        if category is not None:
            base = base.where(WardrobeItems.category_id == category)
        if color is not None:
            base = base.where(WardrobeItems.color_id == color)
        total = self._session.execute(
            select(func.count()).select_from(base.subquery())
        ).scalar_one()
        sort_columns = {
            "created_at": WardrobeItems.created_at,
            "updated_at": WardrobeItems.updated_at,
            "name": WardrobeItems.name,
        }
        primary = sort_columns.get(sort or "created_at", WardrobeItems.created_at)
        direction = primary.asc() if order == "asc" else primary.desc()
        # Secondary id ordering keeps pagination deterministic on ties.
        rows = self._session.execute(
            base.order_by(direction, WardrobeItems.id.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).scalars()
        records = [self._to_record(r) for r in rows]
        return records, total

    def get_by_id(
        self, *, user_id: UUID, item_id: UUID
    ) -> Optional["WardrobeItemRecord"]:
        row = self._session.execute(
            select(WardrobeItems).where(
                WardrobeItems.id == item_id, WardrobeItems.user_id == user_id
            )
        ).scalar_one_or_none()
        return self._to_record(row) if row else None

    def get_by_id_for_update(
        self, *, user_id: UUID, item_id: UUID
    ) -> Optional["WardrobeItemRecord"]:
        """Lock the owned row before merging partial metadata updates."""
        row = self._session.execute(
            select(WardrobeItems)
            .where(WardrobeItems.id == item_id, WardrobeItems.user_id == user_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        ).scalar_one_or_none()
        return self._to_record(row) if row else None

    def get_by_ids(
        self, *, user_id: UUID, item_ids: Sequence[UUID]
    ) -> list["WardrobeItemRecord"]:
        if not item_ids:
            return []
        rows = self._session.execute(
            select(WardrobeItems).where(
                WardrobeItems.user_id == user_id,
                WardrobeItems.id.in_(list(item_ids)),
            )
        ).scalars().all()
        return [self._to_record(r) for r in rows]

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
        attributes: Optional[dict[str, Any]] = None,
        secondary_categories: Optional[list[str]] = None,
    ) -> "WardrobeItemRecord":
        row = WardrobeItems(
            user_id=user_id,
            name=name,
            category_id=category,
            color_id=color,
            material_id=material,
            is_favorite=isFavorite,
            image_ref=image_ref,
            fit=fit,
            fit_confidence=fit_confidence,
            attributes=attributes,
            secondary_categories=secondary_categories,
        )
        self._session.add(row)
        self._session.flush()
        self._session.refresh(row)
        return self._to_record(row)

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
        attributes: Optional[dict[str, Any]] = None,
        attributes_set: bool = False,
        secondary_categories: Optional[list[str]] = None,
        secondary_categories_set: bool = False,
    ) -> Optional["WardrobeItemRecord"]:
        row = self._session.execute(
            select(WardrobeItems).where(
                WardrobeItems.id == item_id, WardrobeItems.user_id == user_id
            )
        ).scalar_one_or_none()
        if row is None:
            return None
        if name is not None:
            row.name = name
        if category is not None:
            row.category_id = category
        if color is not None:
            row.color_id = color
        if material_set:
            # Explicit null clears the optional material; an omitted field
            # never reaches here (the use case passes material_set=False).
            row.material_id = material
        if isFavorite is not None:
            row.is_favorite = isFavorite
        if image_ref_set:
            # Explicit null clears the image reference; an omitted field
            # never reaches here (the use case passes image_ref_set=False).
            row.image_ref = image_ref
        if fit_set:
            # Explicit null clears the observed fit; an omitted field never
            # reaches here (the use case passes fit_set=False).
            row.fit = fit
        if fit_confidence_set:
            # Explicit null clears the fit confidence; an omitted field never
            # reaches here (the use case passes fit_confidence_set=False).
            row.fit_confidence = fit_confidence
        if attributes_set:
            # Explicit null clears the whole envelope; per-attribute clears are
            # merged by the use case before reaching here.
            row.attributes = attributes
        if secondary_categories_set:
            row.secondary_categories = secondary_categories
        # W-4 contract: the server refreshes updatedAt on every update.
        row.updated_at = func.now()
        self._session.flush()
        self._session.refresh(row)
        return self._to_record(row)

    def delete(
        self, *, user_id: UUID, item_id: UUID
    ) -> None:
        row = self._session.execute(
            select(WardrobeItems).where(
                WardrobeItems.id == item_id, WardrobeItems.user_id == user_id
            )
        ).scalar_one_or_none()
        if row is not None:
            self._session.delete(row)
            self._session.flush()

    def get_insight_summary(self, *, user_id: UUID) -> "WardrobeInsightSummary":
        """One aggregate query: per-category counts + favorites, owner-scoped.

        Read-only; no rows loaded. Inactive vocabulary codes are excluded so
        retired categories are never reported as gaps.
        """
        rows = self._session.execute(
            select(
                WardrobeCategories.code,
                func.count(WardrobeItems.id),
                func.count(WardrobeItems.id).filter(
                    WardrobeItems.is_favorite.is_(True)
                ),
            )
            .outerjoin(
                WardrobeItems,
                and_(
                    WardrobeItems.category_id == WardrobeCategories.code,
                    WardrobeItems.user_id == user_id,
                ),
            )
            .where(WardrobeCategories.active.is_(True))
            .group_by(WardrobeCategories.code)
            .order_by(WardrobeCategories.code)
        ).all()
        counts = {code: item_count for code, item_count, _ in rows}
        favorites = sum(fav_count for _, _, fav_count in rows)
        return WardrobeInsightSummary(
            total=sum(counts.values()),
            favorite_count=favorites,
            counts_by_category=counts,
        )

    def commit(self) -> None:
        self._session.commit()

    def rollback(self) -> None:
        self._session.rollback()

    @staticmethod
    def _to_record(row: WardrobeItems) -> "WardrobeItemRecord":
        return WardrobeItemRecord(
            id=row.id,
            user_id=row.user_id,
            name=row.name,
            category=row.category_id,
            color=row.color_id,
            material=row.material_id,
            is_favorite=row.is_favorite,
            fit=row.fit,
            fit_confidence=row.fit_confidence,
            image_ref=row.image_ref,
            created_at=row.created_at,
            updated_at=row.updated_at,
            attributes=row.attributes,
            secondary_categories=row.secondary_categories,
        )


class WearEventRepositorySQL:
    """SQLAlchemy repository implementation for wear events (STEP 15.4).

    Owner-scoped (OW-1) like every other repository here. `wardrobe_item_id`
    is a plain UUID with no ORM relationship — the use case validates each
    ID against the owner's current wardrobe before logging, and reads never
    join items (stale UUIDs simply resolve to nothing downstream).
    """

    def __init__(self, session: Session) -> None:
        self._session = session

    def log(
        self,
        *,
        user_id: UUID,
        wardrobe_item_id: UUID,
        worn_at,
        wear_group_id: UUID,
        idempotency_key: str,
    ) -> "WearEventRecord":
        row = WardrobeWearEvents(
            user_id=user_id,
            wardrobe_item_id=wardrobe_item_id,
            worn_at=worn_at,
            wear_group_id=wear_group_id,
            idempotency_key=idempotency_key,
        )
        self._session.add(row)
        self._session.flush()
        return self._to_record(row)

    def get_by_idempotency(
        self, *, user_id: UUID, idempotency_key: str
    ) -> list["WearEventRecord"]:
        rows = self._session.execute(
            select(WardrobeWearEvents)
            .where(
                WardrobeWearEvents.user_id == user_id,
                WardrobeWearEvents.idempotency_key == idempotency_key,
            )
            .order_by(WardrobeWearEvents.wardrobe_item_id)
        ).scalars().all()
        return [self._to_record(r) for r in rows]

    def list_for_user(
        self,
        *,
        user_id: UUID,
        page: int,
        page_size: int,
        item_id: Optional[UUID] = None,
    ) -> tuple[list["WearEventRecord"], int]:
        base = select(WardrobeWearEvents).where(
            WardrobeWearEvents.user_id == user_id
        )
        if item_id is not None:
            base = base.where(WardrobeWearEvents.wardrobe_item_id == item_id)
        total = self._session.execute(
            select(func.count()).select_from(base.subquery())
        ).scalar_one()
        # worn_at desc, id asc tiebreak — deterministic pagination on ties
        # (a multi-item POST shares one worn_at across its rows).
        rows = self._session.execute(
            base.order_by(
                WardrobeWearEvents.worn_at.desc(), WardrobeWearEvents.id.asc()
            )
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).scalars()
        return [self._to_record(r) for r in rows], total

    def get_wear_summary(
        self, *, user_id: UUID, recent_since: datetime
    ) -> "WearSummary":
        """Read-only wear-intelligence facts for one owner (STEP 15.6).

        One aggregate query over the FLAT `wardrobe_wear_events` rows LEFT
        JOINed from the owner's current `wardrobe_items` — per-item COUNT
        and MAX(worn_at) computed in SQL, no event rows loaded. The join
        direction is the whole grounding story: unworn items appear with
        count 0 / last-worn None, while historical rows whose item no
        longer exists match nothing and are ignored (the ledger
        `wardrobe_wear_groups.item_ids` is never read). Both sides are
        owner-scoped. Grouping the per-item aggregates into rankings and
        category frequencies happens over at most one row per wardrobe
        item — never over the event history.
        """
        rows = self._session.execute(
            select(
                WardrobeItems.id,
                WardrobeItems.category_id,
                func.count(WardrobeWearEvents.id),
                func.max(WardrobeWearEvents.worn_at),
            )
            .select_from(WardrobeItems)
            .outerjoin(
                WardrobeWearEvents,
                and_(
                    WardrobeWearEvents.wardrobe_item_id == WardrobeItems.id,
                    WardrobeWearEvents.user_id == user_id,
                ),
            )
            .where(WardrobeItems.user_id == user_id)
            .group_by(WardrobeItems.id, WardrobeItems.category_id)
            .order_by(WardrobeItems.id)
        ).all()
        counts: dict[str, int] = {}
        last_worn: dict[str, Optional[datetime]] = {}
        categories: dict[str, int] = {}
        for item_id, category_id, count, max_worn in rows:
            key = str(item_id)
            instant = max_worn
            if instant is not None and instant.tzinfo is not None:
                instant = instant.astimezone(timezone.utc)
            counts[key] = count
            last_worn[key] = instant
            categories[category_id] = categories.get(category_id, 0) + count
        total = sum(counts.values())
        if counts:
            peak = max(counts.values())
            floor = min(counts.values())
        else:
            peak = floor = 0
        most = (
            []
            if total == 0
            else sorted(
                (key for key, count in counts.items() if count == peak),
                key=lambda key: (_worn_rank(last_worn[key], descending=True), key),
            )
        )
        least = sorted(
            (key for key, count in counts.items() if count == floor),
            key=lambda key: (_worn_rank(last_worn[key], descending=False), key),
        )
        unworn = sorted(key for key, count in counts.items() if count == 0)
        recent = sorted(
            (
                key
                for key, instant in last_worn.items()
                if instant is not None and instant >= recent_since
            ),
            key=lambda key: (_worn_rank(last_worn[key], descending=True), key),
        )
        return WearSummary(
            total_wears=total,
            wear_counts=counts,
            last_worn=last_worn,
            most_worn_item_ids=most,
            least_worn_item_ids=least,
            unworn_item_ids=unworn,
            recently_worn_item_ids=recent,
            wears_by_category=dict(sorted(categories.items())),
        )

    def commit(self) -> None:
        self._session.commit()

    def rollback(self) -> None:
        self._session.rollback()

    @staticmethod
    def _to_record(row: WardrobeWearEvents) -> "WearEventRecord":
        # Normalize to UTC: psycopg returns timestamptz in the connection's
        # TimeZone, so without this a fresh insert (UTC) and its idempotent
        # replay (DB zone) would render the same instant differently —
        # byte-identical replay requires one stable zone.
        worn_at = row.worn_at
        if worn_at is not None and worn_at.tzinfo is not None:
            worn_at = worn_at.astimezone(timezone.utc)
        created_at = row.created_at
        if created_at is not None and created_at.tzinfo is not None:
            created_at = created_at.astimezone(timezone.utc)
        return WearEventRecord(
            id=row.id,
            user_id=row.user_id,
            wardrobe_item_id=row.wardrobe_item_id,
            worn_at=worn_at,
            wear_group_id=row.wear_group_id,
            idempotency_key=row.idempotency_key,
            created_at=created_at,
        )


class WearGroupRepositorySQL:
    """SQLAlchemy repository for the wear-action ledger (STEP 15.4B).

    Owner-scoped (OW-1). The `create_group` insert is the whole-request
    idempotency arbiter: `UNIQUE(user_id, idempotency_key)` makes
    concurrent same-key writers serialize on the index — the loser gets an
    `IntegrityError` only after the winner's transaction ends, so a
    rollback followed by `get_by_idempotency` always observes the durable
    outcome (replay vs 409). No generic idempotency framework.
    """

    def __init__(self, session: Session) -> None:
        self._session = session

    def create_group(
        self,
        *,
        user_id: UUID,
        idempotency_key: str,
        item_ids: list[str],
        worn_at,
        saved_look_id: Optional[UUID] = None,
    ) -> "WearGroupRecord":
        row = WardrobeWearGroups(
            user_id=user_id,
            idempotency_key=idempotency_key,
            item_ids=list(item_ids),
            worn_at=worn_at,
            saved_look_id=saved_look_id,
        )
        self._session.add(row)
        self._session.flush()
        return self._to_record(row)

    def get_by_idempotency(
        self, *, user_id: UUID, idempotency_key: str
    ) -> Optional["WearGroupRecord"]:
        row = self._session.execute(
            select(WardrobeWearGroups).where(
                WardrobeWearGroups.user_id == user_id,
                WardrobeWearGroups.idempotency_key == idempotency_key,
            )
        ).scalar_one_or_none()
        return self._to_record(row) if row else None

    def outfit_wear_stats(
        self, *, user_id: UUID, saved_look_ids: Sequence[UUID]
    ) -> dict[UUID, tuple[int, datetime]]:
        if not saved_look_ids:
            return {}
        rows = self._session.execute(
            select(
                WardrobeWearGroups.saved_look_id,
                func.count(WardrobeWearGroups.id),
                func.max(WardrobeWearGroups.worn_at),
            )
            .where(
                WardrobeWearGroups.user_id == user_id,
                WardrobeWearGroups.saved_look_id.in_(list(saved_look_ids)),
            )
            .group_by(WardrobeWearGroups.saved_look_id)
        ).all()
        result: dict[UUID, tuple[int, datetime]] = {}
        for saved_look_id, count, last_worn_at in rows:
            if saved_look_id is None or last_worn_at is None:
                continue
            if last_worn_at.tzinfo is not None:
                last_worn_at = last_worn_at.astimezone(timezone.utc)
            result[saved_look_id] = (int(count), last_worn_at)
        return result

    def commit(self) -> None:
        self._session.commit()

    def rollback(self) -> None:
        self._session.rollback()

    @staticmethod
    def _to_record(row: WardrobeWearGroups) -> "WearGroupRecord":
        # Same UTC normalization as wear rows: byte-identical replay needs
        # one stable zone regardless of the connection TimeZone.
        worn_at = row.worn_at
        if worn_at is not None and worn_at.tzinfo is not None:
            worn_at = worn_at.astimezone(timezone.utc)
        created_at = row.created_at
        if created_at is not None and created_at.tzinfo is not None:
            created_at = created_at.astimezone(timezone.utc)
        return WearGroupRecord(
            id=row.id,
            user_id=row.user_id,
            idempotency_key=row.idempotency_key,
            item_ids=list(row.item_ids or []),
            worn_at=worn_at,
            created_at=created_at,
            saved_look_id=row.saved_look_id,
        )


class VocabularyRepositorySQL:
    """SQLAlchemy read of one system vocabulary table (M5 `#19`/`#20`).

    System-owned, never user-scoped (KN-2/KN-9): only `active` rows, in
    deterministic `(sort_order, code)` order. Read-only — no commit, no
    write, no user data. `model` is `WardrobeCategories` or `Colors`
    (identical vocab columns).
    """

    def __init__(self, session: Session, model) -> None:
        self._session = session
        self._model = model

    def list_active(self) -> list["VocabularyRecord"]:
        rows = self._session.execute(
            select(self._model)
            .where(self._model.active.is_(True))
            .order_by(self._model.sort_order.asc(), self._model.code.asc())
        ).scalars().all()
        return [
            VocabularyRecord(code=row.code, label=row.label, sort_order=row.sort_order)
            for row in rows
        ]


class UserEventRepositorySQL:
    """SQLAlchemy event-calendar adapter — OW-1 owner-scoping (M8-A).

    All row methods are owner-scoped (`user_id`) and commit-free: the
    owning use case commits (SavedLook precedent). `flush` exposes
    server-generated ids/timestamps without committing. No signal
    writes, no preference writes (R36 lives in the use case, DEC-015).

    List ordering is deterministic: `event_date` in the requested
    direction, `event_time` the same direction with NULLS LAST
    explicit, then `id` asc as the final tiebreak.
    """

    def __init__(self, session: Session) -> None:
        self._session = session

    def commit(self) -> None:
        self._session.commit()

    def rollback(self) -> None:
        self._session.rollback()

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
    ) -> UserEventRecord:
        row = UserEvent(
            user_id=user_id,
            title=title,
            event_type_id=event_type,
            event_date=event_date,
            event_time=event_time,
            location=location,
            notes=notes,
        )
        self._session.add(row)
        self._session.flush()
        return self._to_record(row)

    def get_for_user(self, *, user_id: UUID, event_id: UUID) -> Optional[UserEventRecord]:
        row = self._session.execute(
            select(UserEvent).where(
                UserEvent.id == event_id, UserEvent.user_id == user_id
            )
        ).scalar_one_or_none()
        return self._to_record(row) if row else None

    def list_for_user(
        self,
        *,
        user_id: UUID,
        from_date: Optional[date] = None,
        order: str = "asc",
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[UserEventRecord], int]:
        base = select(UserEvent).where(UserEvent.user_id == user_id)
        if from_date is not None:
            base = base.where(UserEvent.event_date >= from_date)
        total = self._session.execute(
            select(func.count()).select_from(base.subquery())
        ).scalar_one()
        date_col = UserEvent.event_date.asc() if order == "asc" else UserEvent.event_date.desc()
        time_col = UserEvent.event_time.asc().nullslast() if order == "asc" else UserEvent.event_time.desc().nullslast()
        rows = self._session.execute(
            base.order_by(date_col, time_col, UserEvent.id.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).scalars()
        return [self._to_record(r) for r in rows], total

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
    ) -> Optional[UserEventRecord]:
        row = self._session.execute(
            select(UserEvent).where(
                UserEvent.id == event_id, UserEvent.user_id == user_id
            )
        ).scalar_one_or_none()
        if row is None:
            return None
        row.title = title
        row.event_type_id = event_type
        row.event_date = event_date
        row.event_time = event_time
        row.location = location
        row.notes = notes
        # M8-B contract: the server refreshes updatedAt on every update
        # (wardrobe W-4 precedent).
        row.updated_at = func.now()
        self._session.flush()
        self._session.refresh(row)
        return self._to_record(row)

    def delete(
        self, *, user_id: UUID, event_id: UUID
    ) -> None:
        row = self._session.execute(
            select(UserEvent).where(
                UserEvent.id == event_id, UserEvent.user_id == user_id
            )
        ).scalar_one_or_none()
        if row is not None:
            self._session.delete(row)
            self._session.flush()

    @staticmethod
    def _to_record(row: UserEvent) -> UserEventRecord:
        return UserEventRecord(
            id=row.id,
            user_id=row.user_id,
            title=row.title,
            event_type=row.event_type_id,
            event_date=row.event_date,
            event_time=row.event_time,
            location=row.location,
            notes=row.notes,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )


class EventTypeRepositorySQL:
    """SQLAlchemy read of the M8 `event_types` vocabulary (M8-A).

    System-owned, never user-scoped (K9.1): only `active` rows, in
    deterministic `(sort_order, code)` order (DEC-015, Vocabulary
    precedent). Read-only — no commit, no write, no user data.
    """

    def __init__(self, session: Session) -> None:
        self._session = session

    def list_active(self) -> list["VocabularyRecord"]:
        rows = self._session.execute(
            select(EventType)
            .where(EventType.active.is_(True))
            .order_by(EventType.sort_order.asc(), EventType.code.asc())
        ).scalars().all()
        return [
            VocabularyRecord(code=row.code, label=row.label, sort_order=row.sort_order)
            for row in rows
        ]

    def get_by_code(self, *, code: str) -> Optional["VocabularyRecord"]:
        row = self._session.execute(
            select(EventType).where(
                EventType.code == code, EventType.active.is_(True)
            )
        ).scalar_one_or_none()
        if row is None:
            return None
        return VocabularyRecord(code=row.code, label=row.label, sort_order=row.sort_order)


class FeedbackRepositorySQL:
    """SQLAlchemy append-only store for M11 reactions (UC-32).

    One INSERT per submit (tier 1); idempotent replay is keyed by
    `(user_id, idempotency_key)` (M7 precedent). No commit inside row
    methods — the owning use case commits.
    """

    def __init__(self, session: Session) -> None:
        self._session = session

    @staticmethod
    def _to_record(row: FeedbackEvents) -> FeedbackEventRecord:
        return FeedbackEventRecord(
            id=row.id,
            user_id=row.user_id,
            target_look_id=row.target_look_id,
            target_saved_look_id=row.target_saved_look_id,
            rating=row.rating,
            reason=row.reason,
            idempotency_key=row.idempotency_key,
            occurred_at=row.occurred_at,
        )

    def insert(
        self,
        *,
        user_id: UUID,
        target_look_id: Optional[str],
        target_saved_look_id: Optional[UUID],
        rating: str,
        reason: Optional[str],
        idempotency_key: str,
    ) -> FeedbackEventRecord:
        row = FeedbackEvents(
            user_id=user_id,
            target_look_id=target_look_id,
            target_saved_look_id=target_saved_look_id,
            rating=rating,
            reason=reason,
            idempotency_key=idempotency_key,
        )
        self._session.add(row)
        self._session.flush()
        return self._to_record(row)

    def get_by_idempotency(
        self, *, user_id: UUID, idempotency_key: str
    ) -> Optional[FeedbackEventRecord]:
        row = self._session.execute(
            select(FeedbackEvents).where(
                FeedbackEvents.user_id == user_id,
                FeedbackEvents.idempotency_key == idempotency_key,
            )
        ).scalar_one_or_none()
        return self._to_record(row) if row else None

    def list_for_user(
        self, *, user_id: UUID, limit: int = 100
    ) -> list[FeedbackEventRecord]:
        rows = (
            self._session.execute(
                select(FeedbackEvents)
                .where(FeedbackEvents.user_id == user_id)
                .order_by(FeedbackEvents.occurred_at.asc(), FeedbackEvents.id.asc())
                .limit(limit)
            )
            .scalars()
            .all()
        )
        return [self._to_record(row) for row in rows]

    def list_for_learning(
        self, *, user_id: UUID, after: datetime, limit: int,
    ) -> list[FeedbackEventRecord]:
        rows = self._session.scalars(
            select(FeedbackEvents)
            .where(FeedbackEvents.user_id == user_id, FeedbackEvents.occurred_at > after)
            .order_by(FeedbackEvents.occurred_at.desc(), FeedbackEvents.id.desc())
            .limit(limit)
        )
        return [self._to_record(row) for row in rows]

    def commit(self) -> None:
        self._session.commit()

    def rollback(self) -> None:
        self._session.rollback()


class LookRepositorySQL:
    """SQLAlchemy existence read for catalog looks (M11 target check).

    System-owned, never user-scoped (KN catalog): resolves a submitted
    `targetLookId` to its canonical code. Read-only — no commit, no
    write, no user data.
    """

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_code(self, *, code: str) -> Optional[str]:
        row = self._session.get(Looks, code)
        if row is None:
            return None
        return row.code

    def get_image_ref_by_code(self, *, code: str) -> Optional[dict[str, Any]]:
        row = self._session.get(Looks, code)
        if row is None or row.deprecated_at is not None:
            return None
        return dict(row.image_ref) if isinstance(row.image_ref, dict) else None

    def get_image_refs_by_codes(
        self, *, codes: Sequence[str]
    ) -> dict[str, Optional[dict[str, Any]]]:
        if not codes:
            return {}
        rows = (
            self._session.query(Looks.code, Looks.image_ref)
            .filter(Looks.code.in_(list(codes)), Looks.deprecated_at.is_(None))
            .all()
        )
        return {
            code: (dict(ref) if isinstance(ref, dict) else None)
            for code, ref in rows
        }


class AuthRepositorySQL:
    """Account + session persistence for the auth module (D-AUTH-1, M1).

    Identity is always the opaque (provider, subject) pair (BC-1); the
    bearer token itself is never persisted — sessions are keyed by its
    SHA-256 digest. Session revocation is revoke-only (a timestamp, no
    row edit otherwise); account deletion cascades to sessions at the
    FK (TRX-8), so no explicit session cleanup exists here.
    """

    def __init__(self, session: Session) -> None:
        self._session = session

    def find_account(
        self, *, auth_provider: str, auth_subject: str
    ) -> Optional[AuthAccountRecord]:
        row = self._session.execute(
            select(Users).where(
                Users.auth_provider == auth_provider,
                Users.auth_subject == auth_subject,
            )
        ).scalar_one_or_none()
        return self._to_account(row) if row is not None else None

    def create_account(
        self,
        *,
        auth_provider: str,
        auth_subject: str,
        display_name: str,
        password_hash: Optional[str],
        idempotency_key: Optional[str],
    ) -> AuthAccountRecord:
        user = Users(
            auth_provider=auth_provider,
            auth_subject=auth_subject,
            display_name=display_name,
            password_hash=password_hash,
            register_idempotency_key=idempotency_key,
        )
        self._session.add(user)
        self._session.flush()
        self._session.add(UserState(user_id=user.id))
        self._session.flush()
        self._session.refresh(user)
        return self._to_account(user)

    def create_session(
        self,
        *,
        session_id: UUID,
        user_id: UUID,
        token_digest: str,
        expires_at: datetime,
    ) -> AuthSessionRecord:
        row = UserSession(
            id=session_id,
            user_id=user_id,
            token_digest=token_digest,
            expires_at=expires_at,
        )
        self._session.add(row)
        self._session.flush()
        self._session.refresh(row)
        return self._to_session(row)

    def find_session(
        self, *, token_digest: str
    ) -> Optional[AuthSessionRecord]:
        row = self._session.execute(
            select(UserSession).where(UserSession.token_digest == token_digest)
        ).scalar_one_or_none()
        return self._to_session(row) if row is not None else None

    def revoke_session(self, *, session_id: UUID) -> None:
        self._session.execute(
            update(UserSession)
            .where(
                UserSession.id == session_id,
                UserSession.revoked_at.is_(None),
            )
            .values(revoked_at=func.now())
        )

    def account_exists(self, *, user_id: UUID) -> bool:
        """Return True if the account row exists."""
        row = self._session.execute(
            select(Users.id).where(Users.id == user_id)
        ).scalar_one_or_none()
        return row is not None

    def collect_user_media_keys(
        self, *, user_id: UUID
    ) -> tuple[list[str], list[UUID]]:
        """Collect all user-owned storage keys and try-on job IDs prior to erasure."""
        from app.infrastructure.db.models import MediaUploadAuthorization
        from app.infrastructure.external.storage import validate_scoped_object_key

        keys: set[str] = set()
        user_str = str(user_id)

        def _add_key(raw: object) -> None:
            if not isinstance(raw, str):
                return
            cleaned = raw.strip()
            if not cleaned:
                return
            try:
                validate_scoped_object_key(cleaned, user_id=user_str)
                keys.add(cleaned)
            except Exception:
                pass

        def _extract_dict_keys(ref: object) -> None:
            if not isinstance(ref, dict):
                return
            for field in (
                "key",
                "objectKey",
                "object_key",
                "canonical_key",
                "canonicalKey",
                "staging_key",
                "stagingKey",
            ):
                _add_key(ref.get(field))

        auth_rows = self._session.execute(
            select(
                MediaUploadAuthorization.staging_key,
                MediaUploadAuthorization.canonical_key,
            ).where(MediaUploadAuthorization.user_id == user_id)
        ).all()
        for staging_key, canonical_key in auth_rows:
            _add_key(staging_key)
            _add_key(canonical_key)

        wardrobe_refs = self._session.execute(
            select(WardrobeItems.image_ref).where(WardrobeItems.user_id == user_id)
        ).scalars()
        for image_ref in wardrobe_refs:
            _extract_dict_keys(image_ref)

        tryon_rows = self._session.execute(
            select(
                TryOnJobModel.id,
                TryOnJobModel.person_media_ref,
                TryOnJobModel.result_media_ref,
            ).where(TryOnJobModel.user_id == user_id)
        ).all()
        tryon_job_ids: list[UUID] = []
        for job_id, person_ref, result_ref in tryon_rows:
            tryon_job_ids.append(job_id)
            _extract_dict_keys(person_ref)
            _extract_dict_keys(result_ref)

        saved_snapshots = self._session.execute(
            select(SavedLooks.snapshot).where(SavedLooks.user_id == user_id)
        ).scalars()
        for snapshot in saved_snapshots:
            if isinstance(snapshot, dict):
                _add_key(snapshot.get("scanImageKey"))

        run_media = self._session.execute(
            select(AnalysisRuns.input_media).where(AnalysisRuns.user_id == user_id)
        ).scalars()
        for input_media in run_media:
            _extract_dict_keys(input_media)

        return sorted(keys), tryon_job_ids

    def delete_account(self, *, user_id: UUID) -> bool:
        """Delete one account; DB CASCADE removes all user-owned rows (TRX-8).

        Returns False when the account is already gone (caller maps to
        404 — idempotent erasure). Knowledge/vocabulary rows survive:
        they carry no user FK (RESTRICT/SET NULL guards hold).
        """
        # Lock UserState before Users so concurrent goal/progress/action writes
        # (which lock UserState first and then acquire FK share on Users) never deadlock.
        self._session.execute(
            select(UserState.user_id).where(UserState.user_id == user_id).with_for_update()
        ).scalar_one_or_none()
        row = self._session.execute(
            select(Users).where(Users.id == user_id).with_for_update()
        ).scalar_one_or_none()
        if row is None:
            return False
        self._session.delete(row)
        self._session.flush()
        return True

    def commit(self) -> None:
        self._session.commit()

    def rollback(self) -> None:
        self._session.rollback()

    @staticmethod
    def _to_account(row: Users) -> AuthAccountRecord:
        return AuthAccountRecord(
            user_id=row.id,
            auth_provider=row.auth_provider,
            auth_subject=row.auth_subject,
            display_name=row.display_name,
            password_hash=row.password_hash,
            register_idempotency_key=row.register_idempotency_key,
        )

    @staticmethod
    def _to_session(row: UserSession) -> AuthSessionRecord:
        return AuthSessionRecord(
            id=row.id,
            user_id=row.user_id,
            token_digest=row.token_digest,
            expires_at=row.expires_at,
            revoked_at=row.revoked_at,
        )


class DiscoveryRepositorySQL:
    """Discovery collection persistence (D3).

    Each method is one committed unit of work, so a partially completed run
    keeps the records it already persisted and its counters stay truthful.
    ``upsert_product`` keys a canonical product by the unique
    ``product_source_map(source, source_product_id)`` identity — no
    name-based cross-source merging.
    """

    def __init__(self, session: Session) -> None:
        self._session = session

    def start_run(self, *, source: str) -> UUID:
        run = CollectionRun(source=source)
        self._session.add(run)
        self._session.commit()
        return run.id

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
        row = RawSourceRecord(
            collection_run_id=run_id,
            source=source,
            source_record_id=source_record_id,
            payload=payload,
            payload_hash=payload_hash,
            source_timestamp=source_timestamp,
        )
        self._session.add(row)
        try:
            self._session.commit()
            return row.id, True
        except IntegrityError:
            # uq_raw_source_records_source_payload_hash — identical payload
            # already stored; return the existing row instead of duplicating.
            self._session.rollback()
            existing_id = self._session.execute(
                select(RawSourceRecord.id).where(
                    RawSourceRecord.source == source,
                    RawSourceRecord.payload_hash == payload_hash,
                )
            ).scalar_one()
            return existing_id, False

    def mark_raw(self, *, raw_id: UUID, status: str, error: Optional[str]) -> None:
        self._session.execute(
            update(RawSourceRecord)
            .where(RawSourceRecord.id == raw_id)
            .values(
                processing_status=status,
                processing_error=error,
                updated_at=func.now(),
            )
        )
        self._session.commit()

    @staticmethod
    def _db_attributes(product: NormalizedProduct) -> dict:
        """Fashion attributes plus the reserved validated-identifier sub-key."""
        identifiers: dict = {}
        if product.gtin:
            identifiers["gtin"] = product.gtin
        if product.manufacturer_id:
            identifiers["manufacturer_id"] = product.manufacturer_id
        if not identifiers:
            return dict(product.attributes)
        return {**product.attributes, _IDENTIFIERS_KEY: identifiers}

    def _update_product_fields(self, product_id: UUID, product: NormalizedProduct) -> None:
        """Refresh canonical fields from a newer observation of the same identity.

        Required fields (title) are always refreshed; optional fields are only
        overwritten when the new observation provides them. The price and
        currency instead describe the latest primary observation, and are
        refreshed together. Attributes are merged key-wise.
        """
        row = self._session.get(Product, product_id)
        row.title = product.title
        for attr in ("brand", "category", "subcategory", "product_url"):
            value = getattr(product, attr)
            if value is not None:
                setattr(row, attr, value)
        row.price = product.price
        row.currency = product.currency
        if product.availability is not None:
            row.availability = product.availability
        if product.image_urls:
            row.image_urls = list(product.image_urls)
        new_attributes = self._db_attributes(product)
        merged = dict(row.attributes or {})
        for key, value in new_attributes.items():
            if key == _IDENTIFIERS_KEY and isinstance(merged.get(key), dict):
                merged[key] = {**merged[key], **value}
            else:
                merged[key] = value
        if merged:
            row.attributes = merged
        row.last_verified_at = func.now()

    def _product_id_by_gtin(self, gtin: Optional[str]) -> Optional[UUID]:
        if not gtin:
            return None
        return self._session.execute(
            select(Product.id)
            .where(Product.attributes[_IDENTIFIERS_KEY]["gtin"].astext == gtin)
            .limit(1)
        ).scalar_one_or_none()

    def _possible_match_product_ids(self, product: NormalizedProduct) -> tuple[UUID, ...]:
        if not product.brand or not product.category:
            return ()
        rows = (
            self._session.execute(
                select(Product.id)
                .where(
                    func.lower(Product.brand) == product.brand.lower(),
                    func.lower(Product.category) == product.category.lower(),
                )
                .limit(5)
            )
            .scalars()
            .all()
        )
        return tuple(rows)

    def _record_observation(
        self,
        *,
        product_id: UUID,
        product: NormalizedProduct,
        run_id: UUID,
        source: str,
        source_product_id: str,
        raw_id: UUID,
        payload_hash: str,
    ) -> None:
        """Append one observation row in the current (uncommitted) transaction.

        ``observed_at`` is left to the database's ``now()`` (collection time);
        ``source_timestamp`` records the source's own publication/update time
        only when it actually supplied one. Optional metrics stay NULL when
        absent (never zero).
        """
        self._session.add(
            ProductObservation(
                product_id=product_id,
                source=source,
                source_product_id=source_product_id,
                collection_run_id=run_id,
                raw_source_record_id=raw_id,
                payload_hash=payload_hash,
                source_timestamp=product.observed_at,
                price=product.price,
                currency=product.currency,
                availability=product.availability,
            )
        )

    def _is_primary_source(
        self, product_id: UUID, source: str, source_product_id: str
    ) -> bool:
        """True if (source, source_product_id) was the original creator of this canonical product."""
        first_map = self._session.execute(
            select(ProductSourceMap)
            .where(ProductSourceMap.product_id == product_id)
            .order_by(ProductSourceMap.created_at.asc())
            .limit(1)
        ).scalar_one_or_none()
        if first_map is None:
            return True
        return (
            first_map.source == source
            and first_map.source_product_id == source_product_id
        )

    def _get_or_create_retailer(self, source: str) -> Retailer:
        """Get or create the Retailer entity for a source adapter slug."""
        retailer = self._session.execute(
            select(Retailer).where(Retailer.slug == source)
        ).scalar_one_or_none()
        if retailer is None:
            known_retailers = {
                "amazon_in": ("Amazon India", "amazon.in"),
                "flipkart": ("Flipkart", "flipkart.com"),
                "myntra": ("Myntra", "myntra.com"),
                "ajio": ("Ajio", "ajio.com"),
                "tata_cliq": ("Tata CLiQ", "tatacliq.com"),
            }
            name, domain = known_retailers.get(
                source,
                (source.replace("_", " ").title(), f"{source.replace('_', '')}.com"),
            )
            retailer = Retailer(
                slug=source,
                name=name,
                domain=domain,
                is_active=True,
            )
            self._session.add(retailer)
            self._session.flush()
        return retailer

    def _find_or_create_variant(
        self, product_id: UUID, product: NormalizedProduct, raw_id: Optional[UUID] = None
    ) -> Optional[UUID]:
        """Optionally resolve or create a ProductVariant if variant attributes exist."""
        payload: dict = {}
        if raw_id:
            raw_rec = self._session.get(RawSourceRecord, raw_id)
            if raw_rec and isinstance(raw_rec.payload, dict):
                payload = raw_rec.payload

        size = (
            getattr(product, "size", None)
            or product.attributes.get("size")
            or payload.get("size")
            or (payload.get("attributes", {}).get("size") if isinstance(payload.get("attributes"), dict) else None)
        )
        color = (
            getattr(product, "color", None)
            or product.attributes.get("color")
            or payload.get("color")
            or (payload.get("attributes", {}).get("color") if isinstance(payload.get("attributes"), dict) else None)
        )
        sku = (
            getattr(product, "sku", None)
            or product.attributes.get("sku")
            or payload.get("sku")
            or (payload.get("attributes", {}).get("sku") if isinstance(payload.get("attributes"), dict) else None)
        )
        gtin = product.gtin or payload.get("gtin")

        if not (size or color or sku):
            return None

        stmt = select(ProductVariant).where(ProductVariant.product_id == product_id)
        if sku:
            stmt = stmt.where(ProductVariant.sku == str(sku))
        if size:
            stmt = stmt.where(ProductVariant.size == str(size))
        if color:
            stmt = stmt.where(ProductVariant.color == str(color))
        existing = self._session.execute(stmt.limit(1)).scalar_one_or_none()
        if existing is not None:
            return existing.id

        variant_attrs = dict(product.attributes)
        if size and "size" not in variant_attrs:
            variant_attrs["size"] = str(size)
        if color and "color" not in variant_attrs:
            variant_attrs["color"] = str(color)
        if sku and "sku" not in variant_attrs:
            variant_attrs["sku"] = str(sku)

        variant = ProductVariant(
            product_id=product_id,
            sku=str(sku)[:100] if sku else None,
            gtin=str(gtin)[:14] if gtin else None,
            size=str(size)[:50] if size else None,
            color=str(color)[:50] if color else None,
            attributes=variant_attrs,
        )
        self._session.add(variant)
        self._session.flush()
        return variant.id

    def _upsert_retailer_offer(
        self,
        *,
        product_id: UUID,
        retailer_id: UUID,
        variant_id: Optional[UUID],
        source_product_id: str,
        raw_id: UUID,
        product: NormalizedProduct,
    ) -> None:
        """Upsert a retailer-specific product offer and append price history on change."""
        offer = self._session.execute(
            select(RetailerOffer).where(
                RetailerOffer.retailer_id == retailer_id,
                RetailerOffer.source_product_id == source_product_id,
            )
        ).scalar_one_or_none()

        # The offer and price-history tables require a complete monetary pair.
        # The canonical product and observation can retain either missing field.
        if product.price is None or product.currency is None:
            if offer is not None:
                offer.is_active = False
            return

        if offer is None:
            price_val = float(product.price)
            currency_val = product.currency
            avail_val = bool(product.availability) if product.availability is not None else True
            url_val = product.product_url if product.product_url else None
            retailer_row = self._session.get(Retailer, retailer_id)
            from app.domain.services.affiliate_verification import is_amazon_retailer
            skip_price_history = is_amazon_retailer(
                retailer_row.slug if retailer_row is not None else None,
                url_val,
            )
            offer = RetailerOffer(
                product_id=product_id,
                retailer_id=retailer_id,
                variant_id=variant_id,
                source_product_id=source_product_id,
                raw_source_record_id=raw_id,
                product_url=url_val,
                price=price_val,
                currency=currency_val,
                availability=avail_val,
                in_stock=avail_val,
                last_checked_at=func.now(),
                is_active=True,
            )
            self._session.add(offer)
            self._session.flush()
            if not skip_price_history:
                self._session.add(
                    OfferPriceHistory(
                        offer_id=offer.id,
                        price=price_val,
                        currency=currency_val,
                        availability=avail_val,
                        observed_at=product.observed_at or func.now(),
                        raw_source_record_id=raw_id,
                    )
                )
        else:
            new_price = float(product.price)
            price_changed = float(offer.price) != new_price or offer.currency != product.currency
            avail_changed = False
            offer.price = new_price
            offer.currency = product.currency
            offer.is_active = True
            if product.product_url is not None:
                offer.product_url = product.product_url if product.product_url else None
            if product.availability is not None:
                if offer.availability != product.availability:
                    offer.availability = product.availability
                    offer.in_stock = product.availability
                    avail_changed = True
            offer.last_checked_at = func.now()
            offer.raw_source_record_id = raw_id
            offer.updated_at = func.now()
            if variant_id is not None:
                offer.variant_id = variant_id

            retailer_row = self._session.get(Retailer, retailer_id)
            from app.domain.services.affiliate_verification import is_amazon_retailer
            skip_price_history = is_amazon_retailer(
                retailer_row.slug if retailer_row is not None else None,
                offer.product_url,
            )
            if (price_changed or avail_changed) and not skip_price_history:
                self._session.add(
                    OfferPriceHistory(
                        offer_id=offer.id,
                        price=offer.price,
                        currency=offer.currency,
                        availability=offer.availability,
                        observed_at=product.observed_at or func.now(),
                        raw_source_record_id=raw_id,
                    )
                )


    def _sync_product_legacy_fields(self, product_id: UUID) -> None:
        """Synchronize legacy Product columns from active RetailerOffers without database triggers."""
        row = self._session.get(Product, product_id)
        if row is None:
            return

        offers = (
            self._session.execute(
                select(RetailerOffer)
                .where(
                    RetailerOffer.product_id == product_id,
                    RetailerOffer.is_active == True,
                )
            )
            .scalars()
            .all()
        )
        if not offers:
            return

        row.availability = any(o.availability and o.in_stock for o in offers)
        row.last_verified_at = func.now()

    @staticmethod
    def _to_offer_record(
        offer: RetailerOffer,
        retailer: Retailer,
        variant: Optional[ProductVariant] = None,
    ) -> ProductOfferRecord:
        variant_record = None
        if variant is not None:
            variant_record = ProductVariantRecord(
                id=variant.id,
                sku=variant.sku,
                gtin=variant.gtin,
                size=variant.size,
                color=variant.color,
                attributes=dict(variant.attributes or {}),
            )
        return ProductOfferRecord(
            id=offer.id,
            retailer_id=retailer.id,
            retailer_name=retailer.name,
            retailer_slug=retailer.slug,
            price=float(offer.price),
            currency=offer.currency,
            availability=offer.availability,
            product_url=offer.product_url or "",
            affiliate_url=offer.affiliate_url,
            in_stock=offer.in_stock,
            original_price=float(offer.original_price) if offer.original_price is not None else None,
            last_checked_at=offer.last_checked_at,
            retailer_domain=retailer.domain,
            variant=variant_record,
            product_id=offer.product_id,
            is_active=bool(offer.is_active and retailer.is_active),
        )

    def get_product_offers(
        self, product_id: UUID
    ) -> tuple[ProductOfferRecord, ...]:
        """Fetch all active commercial offers for a canonical product from active retailers."""
        rows = (
            self._session.execute(
                select(RetailerOffer, Retailer, ProductVariant)
                .join(Retailer, Retailer.id == RetailerOffer.retailer_id)
                .outerjoin(ProductVariant, ProductVariant.id == RetailerOffer.variant_id)
                .where(
                    RetailerOffer.product_id == product_id,
                    RetailerOffer.is_active == True,
                    Retailer.is_active == True,
                )
                .order_by(
                    RetailerOffer.in_stock.desc(),
                    RetailerOffer.availability.desc(),
                    RetailerOffer.price.asc(),
                    RetailerOffer.created_at.asc(),
                )
            )
            .all()
        )
        return tuple(
            self._to_offer_record(offer, retailer, variant)
            for offer, retailer, variant in rows
        )

    def get_offer_by_id(
        self, offer_id: UUID
    ) -> Optional[ProductOfferRecord]:
        """Fetch a specific retailer offer by its UUID with retailer and variant info."""
        row = (
            self._session.execute(
                select(RetailerOffer, Retailer, ProductVariant)
                .join(Retailer, Retailer.id == RetailerOffer.retailer_id)
                .outerjoin(ProductVariant, ProductVariant.id == RetailerOffer.variant_id)
                .where(RetailerOffer.id == offer_id)
            )
            .first()
        )
        if row is None:
            return None
        offer, retailer, variant = row
        return self._to_offer_record(offer, retailer, variant)

    def upsert_product(
        self,
        *,
        product: NormalizedProduct,
        run_id: UUID,
        source: str,
        source_product_id: str,
        raw_id: UUID,
        payload_hash: str,
    ) -> IdentityDecision:
        is_fixture = bool(
            product.attributes.get("fixture", False)
            or product.attributes.get("synthetic", False)
            or source in ("fashion_seed", "fixture")
        )

        mapping = self._session.execute(
            select(ProductSourceMap).where(
                ProductSourceMap.source == source,
                ProductSourceMap.source_product_id == source_product_id,
            )
        ).scalar_one_or_none()

        if mapping is not None:
            # Exact source identity re-observed: refresh mapping & record observation
            mapping.raw_source_record_id = raw_id
            mapping.observed_at = product.observed_at
            self._record_observation(
                product_id=mapping.product_id,
                product=product,
                run_id=run_id,
                source=source,
                source_product_id=source_product_id,
                raw_id=raw_id,
                payload_hash=payload_hash,
            )

            if is_fixture:
                # Synthetic fixtures maintain fields directly on Product row
                self._update_product_fields(mapping.product_id, product)
            else:
                retailer = self._get_or_create_retailer(source)
                variant_id = self._find_or_create_variant(mapping.product_id, product, raw_id=raw_id)
                self._upsert_retailer_offer(
                    product_id=mapping.product_id,
                    retailer_id=retailer.id,
                    variant_id=variant_id,
                    source_product_id=source_product_id,
                    raw_id=raw_id,
                    product=product,
                )
                # Primary source refreshes canonical metadata on Product; secondary source never overwrites
                if self._is_primary_source(mapping.product_id, source, source_product_id):
                    self._update_product_fields(mapping.product_id, product)
                self._sync_product_legacy_fields(mapping.product_id)

            self._session.commit()
            return IdentityDecision(MATCH_EXACT, mapping.product_id)

        decision = resolve_identity(
            product,
            IdentityCandidates(
                stable_id_product_id=self._product_id_by_gtin(product.gtin),
                possible_match_product_ids=self._possible_match_product_ids(product),
            ),
        )

        if decision.match_status == MATCH_VERIFIED:
            # Verified cross-source listing: attach another mapping to the
            # existing product. Its canonical fields belong to the first
            # listing and are NOT overwritten by a different source.
            self._session.add(
                ProductSourceMap(
                    product_id=decision.product_id,
                    source=source,
                    source_product_id=source_product_id,
                    raw_source_record_id=raw_id,
                    observed_at=product.observed_at,
                )
            )
            self._record_observation(
                product_id=decision.product_id,
                product=product,
                run_id=run_id,
                source=source,
                source_product_id=source_product_id,
                raw_id=raw_id,
                payload_hash=payload_hash,
            )
            if not is_fixture:
                retailer = self._get_or_create_retailer(source)
                variant_id = self._find_or_create_variant(decision.product_id, product, raw_id=raw_id)
                self._upsert_retailer_offer(
                    product_id=decision.product_id,
                    retailer_id=retailer.id,
                    variant_id=variant_id,
                    source_product_id=source_product_id,
                    raw_id=raw_id,
                    product=product,
                )
                self._sync_product_legacy_fields(decision.product_id)

            self._session.commit()
            return decision

        row = Product(
            title=product.title,
            brand=product.brand,
            category=product.category,
            subcategory=product.subcategory,
            attributes=self._db_attributes(product),
            price=product.price,
            currency=product.currency,
            availability=product.availability if product.availability is not None else True,
            product_url=product.product_url,
            image_urls=list(product.image_urls),
        )
        self._session.add(row)
        self._session.flush()
        self._session.add(
            ProductSourceMap(
                product_id=row.id,
                source=source,
                source_product_id=source_product_id,
                raw_source_record_id=raw_id,
                observed_at=product.observed_at,
            )
        )
        self._record_observation(
            product_id=row.id,
            product=product,
            run_id=run_id,
            source=source,
            source_product_id=source_product_id,
            raw_id=raw_id,
            payload_hash=payload_hash,
        )
        if not is_fixture:
            retailer = self._get_or_create_retailer(source)
            variant_id = self._find_or_create_variant(row.id, product, raw_id=raw_id)
            self._upsert_retailer_offer(
                product_id=row.id,
                retailer_id=retailer.id,
                variant_id=variant_id,
                source_product_id=source_product_id,
                raw_id=raw_id,
                product=product,
            )
            self._sync_product_legacy_fields(row.id)

        self._session.commit()
        return decision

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
    ) -> None:
        if error_summary is not None:
            error_summary = error_summary[:2000]
        self._session.execute(
            update(CollectionRun)
            .where(CollectionRun.id == run_id)
            .values(
                status=status,
                finished_at=func.now(),
                fetched_count=fetched,
                inserted_count=inserted,
                updated_count=updated,
                skipped_count=skipped,
                failed_count=failed,
                error_summary=error_summary,
                updated_at=func.now(),
            )
        )
        self._session.commit()

    def rollback(self) -> None:
        self._session.rollback()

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
        stmt = (
            select(RawSourceRecord.id)
            .where(
                RawSourceRecord.source == source,
                RawSourceRecord.fetched_at < older_than,
            )
            .order_by(RawSourceRecord.fetched_at.asc())
            .limit(batch_limit)
        )
        raw_ids = list(self._session.execute(stmt).scalars().all())
        if not raw_ids:
            return 0

        self._session.execute(
            delete(RawSourceRecord).where(RawSourceRecord.id.in_(raw_ids))
        )
        self._session.commit()
        return len(raw_ids)

    def count_expired_source_records(
        self,
        *,
        source: str,
        older_than: datetime,
    ) -> int:
        """Count raw source records for a specific source older than a cutoff date."""
        stmt = (
            select(func.count())
            .select_from(RawSourceRecord)
            .where(
                RawSourceRecord.source == source,
                RawSourceRecord.fetched_at < older_than,
            )
        )
        return self._session.execute(stmt).scalar_one()

    @staticmethod
    def _to_catalog_product(
        row: Product, offers: tuple[ProductOfferRecord, ...] = ()
    ) -> CatalogProductRecord:
        """Convert a SQLAlchemy Product row into an immutable CatalogProductRecord."""
        return CatalogProductRecord(
            id=row.id,
            title=row.title,
            brand=row.brand,
            category=row.category,
            subcategory=row.subcategory,
            attributes=dict(row.attributes or {}),
            price=float(row.price) if row.price is not None else None,
            currency=row.currency,
            availability=row.availability,
            product_url=row.product_url,
            image_urls=tuple(row.image_urls or ()),
            offers=offers,
            first_seen_at=row.first_seen_at,
            last_verified_at=row.last_verified_at,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    def get_by_id(self, product_id: UUID) -> Optional[CatalogProductRecord]:
        """Fetch a single catalog product by its canonical UUID with active offers."""
        row = self._session.get(Product, product_id)
        if row is None:
            return None
        offers = self.get_product_offers(product_id)
        return self._to_catalog_product(row, offers=offers)

    def _build_filter_clauses(self, criteria: ProductFilterCriteria) -> list[Any]:
        """Compile hard filter criteria into SQLAlchemy WHERE expressions."""
        clauses: list[Any] = []

        # Synthetic fixture filtering
        if not criteria.include_synthetic:
            clauses.append(
                func.coalesce(
                    cast(Product.attributes["synthetic"].astext, Boolean), False
                ).is_(False)
            )
            clauses.append(
                func.coalesce(
                    cast(Product.attributes["fixture"].astext, Boolean), False
                ).is_(False)
            )

        # Categories inclusion / exclusion
        if criteria.categories:
            clauses.append(
                func.lower(Product.category).in_([c.lower().strip() for c in criteria.categories])
            )
        if criteria.exclude_categories:
            clauses.append(
                func.lower(Product.category).not_in([c.lower().strip() for c in criteria.exclude_categories])
            )

        # Subcategories inclusion / exclusion
        if criteria.subcategories:
            clauses.append(
                func.lower(Product.subcategory).in_([s.lower().strip() for s in criteria.subcategories])
            )
        if criteria.exclude_subcategories:
            clauses.append(
                func.lower(Product.subcategory).not_in([s.lower().strip() for s in criteria.exclude_subcategories])
            )

        # Brands inclusion / exclusion
        if criteria.brands:
            clauses.append(
                func.lower(Product.brand).in_([b.lower().strip() for b in criteria.brands])
            )
        if criteria.exclude_brands:
            clauses.append(
                func.lower(Product.brand).not_in([b.lower().strip() for b in criteria.exclude_brands])
            )

        # Price boundaries
        if criteria.has_price is True:
            clauses.append(Product.price.is_not(None))
        elif criteria.has_price is False:
            clauses.append(Product.price.is_(None))

        if criteria.min_price is not None:
            clauses.append(Product.price >= criteria.min_price)
        if criteria.max_price is not None:
            clauses.append(Product.price <= criteria.max_price)

        # Currency match
        if criteria.currency is not None:
            clauses.append(Product.currency == criteria.currency.strip().upper())

        # Stock / availability
        if criteria.in_stock_only is True:
            clauses.append(Product.availability.is_(True))
        elif criteria.in_stock_only is False:
            clauses.append(Product.availability.is_(False))

        # Images
        if criteria.has_images is True:
            clauses.append(func.jsonb_array_length(Product.image_urls) > 0)
        elif criteria.has_images is False:
            clauses.append(func.jsonb_array_length(Product.image_urls) == 0)

        # Normalized attributes (materials, colors, fits, silhouettes)
        if criteria.materials:
            clauses.append(
                func.lower(Product.attributes["material"].astext).in_(
                    [m.lower().strip() for m in criteria.materials]
                )
            )
        if criteria.colors:
            clauses.append(
                func.lower(Product.attributes["color"].astext).in_(
                    [c.lower().strip() for c in criteria.colors]
                )
            )
        if criteria.fits:
            clauses.append(
                func.lower(Product.attributes["fit"].astext).in_(
                    [f.lower().strip() for f in criteria.fits]
                )
            )
        if criteria.silhouettes:
            clauses.append(
                func.lower(Product.attributes["silhouette"].astext).in_(
                    [s.lower().strip() for s in criteria.silhouettes]
                )
            )

        # Search query (q) across title, brand, category, subcategory
        if criteria.q:
            clean_q = criteria.q.strip()
            if clean_q:
                # Escape SQL LIKE wildcards % and _ and escape character \
                escaped_q = (
                    clean_q.replace("\\", "\\\\")
                    .replace("%", "\\%")
                    .replace("_", "\\_")
                )
                pattern = f"%{escaped_q}%"
                clauses.append(
                    or_(
                        Product.title.ilike(pattern, escape="\\"),
                        Product.brand.ilike(pattern, escape="\\"),
                        Product.category.ilike(pattern, escape="\\"),
                        Product.subcategory.ilike(pattern, escape="\\"),
                    )
                )

        return clauses

    @staticmethod
    def _order_by_terms(sort_order: str) -> list[Any]:
        """Deterministic ordering terms; always tie-breaks by Product.id ASC."""
        sort = sort_order.lower().strip()
        if sort in ("newest", "created_at_desc"):
            return [Product.created_at.desc(), Product.id.asc()]
        if sort in ("oldest", "created_at_asc"):
            return [Product.created_at.asc(), Product.id.asc()]
        if sort == "price_asc":
            return [Product.price.asc().nulls_last(), Product.id.asc()]
        if sort == "price_desc":
            return [Product.price.desc().nulls_last(), Product.id.asc()]
        if sort == "title_asc":
            return [Product.title.asc(), Product.id.asc()]
        if sort == "id_asc":
            return [Product.id.asc()]
        return [Product.created_at.desc(), Product.id.asc()]

    def count_candidates(self, criteria: ProductFilterCriteria) -> int:
        """Count total matching catalog candidates under hard filters."""
        clauses = self._build_filter_clauses(criteria)
        stmt = select(func.count(Product.id))
        if clauses:
            stmt = stmt.where(and_(*clauses))
        return int(self._session.execute(stmt).scalar_one())

    def get_candidates(
        self,
        criteria: ProductFilterCriteria,
        *,
        sort_order: str = "newest",
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[CatalogProductRecord, ...]:
        """Retrieve a bounded, deterministically ordered slice of catalog candidates."""
        clauses = self._build_filter_clauses(criteria)
        stmt = select(Product)
        if clauses:
            stmt = stmt.where(and_(*clauses))
        order_terms = self._order_by_terms(sort_order)
        stmt = stmt.order_by(*order_terms).offset(max(0, offset)).limit(max(1, limit))
        rows = self._session.execute(stmt).scalars().all()
        return tuple(self._to_catalog_product(row) for row in rows)


ProductCandidateRepositorySQL = DiscoveryRepositorySQL
ProductCatalogRepositorySQL = DiscoveryRepositorySQL


class TrendRepositorySQL:
    """Read-only SQL adapter for the D6 trend engine over ``product_observations``.

    Shapes each observation into :class:`ObservationEvidence`, joining the
    canonical product for its ``category`` concept key and its fixture marker
    (``products.attributes.fixture``). No writes; the window is half-open
    ``[window_start, window_end)`` so adjacent windows never double-count.
    """

    def __init__(self, session: Session) -> None:
        self._session = session

    def observations_in_window(
        self, *, window_start: datetime, window_end: datetime
    ) -> tuple[ObservationEvidence, ...]:
        is_fixture = func.coalesce(
            cast(Product.attributes["fixture"].astext, Boolean), False
        )
        rows = self._session.execute(
            select(
                ProductObservation.product_id,
                Product.category,
                ProductObservation.source,
                ProductObservation.observed_at,
                ProductObservation.price,
                ProductObservation.availability,
                is_fixture.label("is_fixture"),
            )
            .join(Product, Product.id == ProductObservation.product_id)
            .where(
                ProductObservation.observed_at >= window_start,
                ProductObservation.observed_at < window_end,
            )
            .order_by(ProductObservation.observed_at)
        ).all()
        return tuple(
            ObservationEvidence(
                product_id=row.product_id,
                category=row.category,
                source=row.source,
                observed_at=row.observed_at,
                price=float(row.price) if row.price is not None else None,
                availability=row.availability,
                is_fixture=bool(row.is_fixture),
            )
            for row in rows
        )


class SearchInterestRepositorySQL:
    """SQL adapter for concept-level search-interest observations (D9B).

    Deliberately separate from the product path: no canonical product, no
    price/availability. ``insert_observation`` is one committed unit of work;
    dedup is enforced by the unique raw-record index and the unique natural key,
    so repeated collection never duplicates or inflates a series. Reads are
    half-open on the observation period ``[start, end)`` (fully contained).
    """

    def __init__(self, session: Session) -> None:
        self._session = session

    def insert_observation(
        self,
        *,
        observation: SearchInterestObservation,
        run_id: UUID,
        raw_id: UUID,
        payload_hash: str,
    ) -> tuple[UUID, bool]:
        row = SearchInterestObservationModel(
            collection_run_id=run_id,
            raw_source_record_id=raw_id,
            source=observation.source,
            metric=observation.metric,
            query_kind=observation.query_kind,
            query_key=observation.query_key,
            query_display=observation.query_display,
            geo_scope=observation.geo_scope,
            geo_scope_type=observation.geo_scope_type,
            aggregation_interval=observation.aggregation_interval,
            period_start=observation.period_start,
            period_end=observation.period_end,
            value=observation.value,
            value_scale=observation.value_scale,
            value_status=observation.value_status,
            is_relative=observation.is_relative,
            source_timestamp=observation.source_timestamp,
            query_config_version=observation.query_config_version,
            synthetic=observation.synthetic,
            payload_hash=payload_hash,
        )
        self._session.add(row)
        try:
            self._session.commit()
            return row.id, True
        except IntegrityError:
            # Duplicate raw record, or the same natural key reached from a
            # differently-hashed payload — keep the first observation.
            self._session.rollback()
            existing_id = self._session.execute(
                select(SearchInterestObservationModel.id).where(
                    SearchInterestObservationModel.source == observation.source,
                    SearchInterestObservationModel.metric == observation.metric,
                    SearchInterestObservationModel.query_kind == observation.query_kind,
                    SearchInterestObservationModel.query_key == observation.query_key,
                    SearchInterestObservationModel.geo_scope == observation.geo_scope,
                    SearchInterestObservationModel.aggregation_interval
                    == observation.aggregation_interval,
                    SearchInterestObservationModel.period_start == observation.period_start,
                    SearchInterestObservationModel.period_end == observation.period_end,
                )
            ).scalar_one_or_none()
            if existing_id is None:
                existing_id = self._session.execute(
                    select(SearchInterestObservationModel.id).where(
                        SearchInterestObservationModel.raw_source_record_id == raw_id
                    )
                ).scalar_one()
            return existing_id, False

    def observations_in_window(
        self, *, window_start: datetime, window_end: datetime
    ) -> tuple[SearchInterestEvidence, ...]:
        rows = self._session.execute(
            select(
                SearchInterestObservationModel.source,
                SearchInterestObservationModel.metric,
                SearchInterestObservationModel.query_kind,
                SearchInterestObservationModel.query_key,
                SearchInterestObservationModel.query_display,
                SearchInterestObservationModel.geo_scope,
                SearchInterestObservationModel.geo_scope_type,
                SearchInterestObservationModel.aggregation_interval,
                SearchInterestObservationModel.period_start,
                SearchInterestObservationModel.period_end,
                SearchInterestObservationModel.value,
                SearchInterestObservationModel.value_scale,
                SearchInterestObservationModel.value_status,
                SearchInterestObservationModel.is_relative,
                SearchInterestObservationModel.source_timestamp,
                SearchInterestObservationModel.observed_at,
                SearchInterestObservationModel.query_config_version,
                SearchInterestObservationModel.synthetic,
            )
            .where(
                SearchInterestObservationModel.period_start >= window_start,
                SearchInterestObservationModel.period_end <= window_end,
            )
            .order_by(
                SearchInterestObservationModel.query_key,
                SearchInterestObservationModel.geo_scope,
                SearchInterestObservationModel.period_start,
            )
        )
        return tuple(
            SearchInterestEvidence(
                source=row.source,
                metric=row.metric,
                query_kind=row.query_kind,
                query_key=row.query_key,
                query_display=row.query_display,
                geo_scope=row.geo_scope,
                geo_scope_type=row.geo_scope_type,
                aggregation_interval=row.aggregation_interval,
                period_start=row.period_start,
                period_end=row.period_end,
                value=float(row.value) if row.value is not None else None,
                value_scale=row.value_scale,
                value_status=row.value_status,
                is_relative=bool(row.is_relative),
                source_timestamp=row.source_timestamp,
                observed_at=row.observed_at,
                query_config_version=row.query_config_version,
                synthetic=bool(row.synthetic),
            )
            for row in rows
        )


class MediaAttentionRepositorySQL:
    """SQL adapter for concept-level media-attention observations (D9B).

    Deliberately separate from the product and search-interest paths.
    Enforces atomic persistence between observations and contributing records,
    natural-key idempotency with version coexistence, savepoint rollback handling,
    provenance cascade awareness, and safe relinking.
    """

    def __init__(self, session: Session) -> None:
        self._session = session

    def insert_observation_with_contributing_records(
        self,
        *,
        observation: MediaAttentionObservation,
        run_id: Optional[UUID],
        contributing_records: Sequence[ContributingRecordAssignment] = (),
    ) -> tuple[UUID, bool]:
        """Atomically persist one observation and its contributing records.

        Returns (observation_id, created). If a natural-key collision occurs,
        the nested savepoint rolls back cleanly without leaving orphan or partial
        rows, leaves the existing observation untouched, optionally relinks any
        unlinked contributing records, and returns (existing_id, False).
        """
        obs_row = MediaAttentionObservationModel(
            collection_run_id=run_id,
            source=observation.source,
            metric=observation.metric,
            query_kind=observation.query_kind,
            query_key=observation.query_key,
            query_display=observation.query_display,
            geo_scope=observation.geo_scope,
            geo_scope_type=observation.geo_scope_type,
            aggregation_interval=observation.aggregation_interval,
            period_start=observation.period_start,
            period_end=observation.period_end,
            value=observation.value,
            value_scale=observation.value_scale,
            value_status=observation.value_status,
            completeness_status=observation.completeness_status,
            raw_article_count=observation.raw_article_count,
            distinct_outlet_count=observation.distinct_outlet_count,
            estimated_deduplicated_story_count=observation.estimated_deduplicated_story_count,
            query_config_version=observation.query_config_version,
            clustering_version=observation.clustering_version,
            contributing_raw_record_count=len(contributing_records),
            provenance_pruned=False,
            source_timestamp=observation.source_timestamp,
            is_relative=observation.is_relative,
            synthetic=observation.synthetic,
        )

        try:
            with self._session.begin_nested():
                self._session.add(obs_row)
                self._session.flush()

                for cr in contributing_records:
                    contrib_row = MediaAttentionContributingRecordModel(
                        observation_id=obs_row.id,
                        raw_source_record_id=cr.raw_source_record_id,
                        similarity_cluster_id=cr.similarity_cluster_id,
                        is_canonical=cr.is_canonical,
                        outlet_domain=cr.outlet_domain,
                    )
                    self._session.add(contrib_row)
                self._session.flush()

            self._session.commit()
            return obs_row.id, True

        except IntegrityError:
            # Savepoint was rolled back automatically by the context manager.
            # Query existing observation by natural key:
            existing_id = self._session.execute(
                select(MediaAttentionObservationModel.id).where(
                    MediaAttentionObservationModel.source == observation.source,
                    MediaAttentionObservationModel.metric == observation.metric,
                    MediaAttentionObservationModel.query_kind == observation.query_kind,
                    MediaAttentionObservationModel.query_key == observation.query_key,
                    MediaAttentionObservationModel.geo_scope == observation.geo_scope,
                    MediaAttentionObservationModel.aggregation_interval
                    == observation.aggregation_interval,
                    MediaAttentionObservationModel.period_start == observation.period_start,
                    MediaAttentionObservationModel.period_end == observation.period_end,
                    MediaAttentionObservationModel.query_config_version
                    == observation.query_config_version,
                    MediaAttentionObservationModel.clustering_version
                    == observation.clustering_version,
                )
            ).scalar_one_or_none()

            if existing_id is None:
                self._session.rollback()
                raise

            # Existing observation found; preserve it without modifying values.
            # If contributing records are provided, relink any unlinked ones.
            if contributing_records:
                self.relink_contributing_records(
                    observation_id=existing_id,
                    contributing_records=contributing_records,
                )
            else:
                self._session.commit()

            return existing_id, False

    def relink_contributing_records(
        self,
        *,
        observation_id: UUID,
        contributing_records: Sequence[ContributingRecordAssignment],
    ) -> int:
        """Insert missing join records for an existing observation.

        Returns count of newly linked records. Resets ``provenance_pruned = False``.
        """
        if not contributing_records:
            return 0

        new_links = 0
        with self._session.begin_nested():
            existing_raw_ids = set(
                self._session.execute(
                    select(
                        MediaAttentionContributingRecordModel.raw_source_record_id
                    ).where(
                        MediaAttentionContributingRecordModel.observation_id
                        == observation_id
                    )
                )
                .scalars()
                .all()
            )

            for cr in contributing_records:
                if cr.raw_source_record_id not in existing_raw_ids:
                    contrib_row = MediaAttentionContributingRecordModel(
                        observation_id=observation_id,
                        raw_source_record_id=cr.raw_source_record_id,
                        similarity_cluster_id=cr.similarity_cluster_id,
                        is_canonical=cr.is_canonical,
                        outlet_domain=cr.outlet_domain,
                    )
                    self._session.add(contrib_row)
                    existing_raw_ids.add(cr.raw_source_record_id)
                    new_links += 1

            self._session.flush()

            if new_links > 0:
                obs = self._session.get(MediaAttentionObservationModel, observation_id)
                if obs is not None:
                    obs.contributing_raw_record_count = len(existing_raw_ids)
                    obs.provenance_pruned = False
                    self._session.flush()

        self._session.commit()
        return new_links

    def observations_in_window(
        self,
        *,
        window_start: datetime,
        window_end: datetime,
        query_key: Optional[str] = None,
        geo_scope: Optional[str] = None,
    ) -> tuple[MediaAttentionEvidence, ...]:
        """Observations whose period is fully contained in ``[window_start, window_end)``.

        Read-only; ordered by ``(query_key, geo_scope, period_start)``.
        """
        stmt = select(MediaAttentionObservationModel).where(
            MediaAttentionObservationModel.period_start >= window_start,
            MediaAttentionObservationModel.period_end <= window_end,
        )
        if query_key is not None:
            stmt = stmt.where(MediaAttentionObservationModel.query_key == query_key)
        if geo_scope is not None:
            stmt = stmt.where(MediaAttentionObservationModel.geo_scope == geo_scope)

        stmt = stmt.order_by(
            MediaAttentionObservationModel.query_key,
            MediaAttentionObservationModel.geo_scope,
            MediaAttentionObservationModel.period_start,
        )

        rows = self._session.execute(stmt).scalars().all()
        return tuple(
            MediaAttentionEvidence(
                observation_id=row.id,
                source=row.source,
                metric=row.metric,
                query_kind=row.query_kind,
                query_key=row.query_key,
                query_display=row.query_display,
                geo_scope=row.geo_scope,
                geo_scope_type=row.geo_scope_type,
                aggregation_interval=row.aggregation_interval,
                period_start=row.period_start,
                period_end=row.period_end,
                value=float(row.value) if row.value is not None else None,
                value_scale=row.value_scale,
                value_status=row.value_status,
                completeness_status=row.completeness_status,
                raw_article_count=row.raw_article_count,
                distinct_outlet_count=row.distinct_outlet_count,
                estimated_deduplicated_story_count=row.estimated_deduplicated_story_count,
                query_config_version=row.query_config_version,
                clustering_version=row.clustering_version,
                contributing_raw_record_count=row.contributing_raw_record_count,
                provenance_pruned=bool(row.provenance_pruned),
                observed_at=row.observed_at,
                source_timestamp=row.source_timestamp,
                synthetic=bool(row.synthetic),
            )
            for row in rows
        )

    def get_contributing_records(
        self,
        *,
        observation_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[ContributingRecordAssignment, ...]:
        """Read drill-down contributing record assignments for an observation."""
        stmt = (
            select(MediaAttentionContributingRecordModel)
            .where(
                MediaAttentionContributingRecordModel.observation_id == observation_id
            )
            .order_by(
                MediaAttentionContributingRecordModel.is_canonical.desc(),
                MediaAttentionContributingRecordModel.outlet_domain,
                MediaAttentionContributingRecordModel.raw_source_record_id,
            )
            .limit(limit)
            .offset(offset)
        )
        rows = self._session.execute(stmt).scalars().all()
        return tuple(
            ContributingRecordAssignment(
                raw_source_record_id=row.raw_source_record_id,
                similarity_cluster_id=row.similarity_cluster_id,
                is_canonical=row.is_canonical,
                outlet_domain=row.outlet_domain,
            )
            for row in rows
        )

    def prune_expired_raw_records(
        self,
        *,
        older_than: datetime,
    ) -> int:
        """Prune raw source records older than a cutoff date.

        Cascades link removal, marks parent observations as ``provenance_pruned = True``,
        and returns the number of pruned raw records.
        """
        # 1. Identify observation IDs linked to raw records about to be deleted
        subq = (
            select(MediaAttentionContributingRecordModel.observation_id)
            .join(
                RawSourceRecord,
                MediaAttentionContributingRecordModel.raw_source_record_id
                == RawSourceRecord.id,
            )
            .where(RawSourceRecord.created_at < older_than)
            .distinct()
        )
        affected_obs_ids = set(self._session.execute(subq).scalars().all())

        # 2. Delete the raw records
        raw_ids_to_del = list(
            self._session.execute(
                select(RawSourceRecord.id).where(RawSourceRecord.created_at < older_than)
            )
            .scalars()
            .all()
        )
        if not raw_ids_to_del:
            return 0

        for raw_id in raw_ids_to_del:
            raw_rec = self._session.get(RawSourceRecord, raw_id)
            if raw_rec is not None:
                self._session.delete(raw_rec)

        self._session.flush()

        # 3. Mark affected observations as provenance_pruned and update retained link count
        for obs_id in affected_obs_ids:
            obs = self._session.get(MediaAttentionObservationModel, obs_id)
            if obs is not None:
                obs.provenance_pruned = True
                retained_count = self._session.execute(
                    select(func.count())
                    .select_from(MediaAttentionContributingRecordModel)
                    .where(
                        MediaAttentionContributingRecordModel.observation_id
                        == obs_id
                    )
                ).scalar_one()
                obs.contributing_raw_record_count = retained_count

        self._session.commit()
        return len(raw_ids_to_del)


class DiscoveryEventRepositorySQL:
    """SQLAlchemy implementation of DiscoveryEventRepository (DISCOVERY-10A)."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_existing_product_ids(self, product_ids: set[UUID]) -> set[UUID]:
        if not product_ids:
            return set()
        stmt = select(Product.id).where(Product.id.in_(product_ids))
        return set(self._session.execute(stmt).scalars().all())

    def persist_events_batch(
        self,
        *,
        events: Sequence[dict[str, Any]],
        user_id: Optional[UUID],
        guest_session_id: Optional[UUID],
    ) -> list[tuple[UUID, str, bool]]:
        if not events:
            return []

        # Enforce identity mutual exclusivity
        if (user_id is not None and guest_session_id is not None) or (
            user_id is None and guest_session_id is None
        ):
            from app.api.errors import validation

            raise validation(
                [
                    {
                        "field": "identity",
                        "error": "Event batch must belong to an authenticated user OR a guest session, never both or neither.",
                    }
                ]
            )

        from app.api.errors import ApiError

        # Intra-batch conflict check
        seen_batch_ids: dict[UUID, str] = {}
        for ev in events:
            cid = ev["client_event_id"]
            phash = ev["payload_hash"]
            if cid in seen_batch_ids:
                if seen_batch_ids[cid] != phash:
                    raise ApiError(
                        status_code=409,
                        code="CONFLICT",
                        message="Event ID collision with conflicting payload in batch.",
                        details={
                            "kind": "duplicate_event_id_conflict",
                            "eventId": str(cid),
                        },
                    )
            else:
                seen_batch_ids[cid] = phash

        # Query existing rows for this identity
        client_event_ids = list({ev["client_event_id"] for ev in events})
        identity_clause = (
            DiscoveryEvent.user_id == user_id
            if user_id is not None
            else DiscoveryEvent.guest_session_id == guest_session_id
        )

        stmt = select(
            DiscoveryEvent.client_event_id, DiscoveryEvent.payload_hash
        ).where(
            identity_clause,
            DiscoveryEvent.client_event_id.in_(client_event_ids),
        )
        existing_rows = dict(self._session.execute(stmt).all())

        results: list[tuple[UUID, str, bool]] = []
        rows_to_insert: list[DiscoveryEvent] = []
        already_handled_in_batch: set[UUID] = set()

        for ev in events:
            cid = ev["client_event_id"]
            phash = ev["payload_hash"]

            if cid in existing_rows:
                db_hash = existing_rows[cid]
                if db_hash == phash:
                    results.append((cid, "acknowledged", True))
                else:
                    raise ApiError(
                        status_code=409,
                        code="CONFLICT",
                        message="Event ID collision with conflicting payload.",
                        details={
                            "kind": "duplicate_event_id_conflict",
                            "eventId": str(cid),
                        },
                    )
            elif cid in already_handled_in_batch:
                # Same payload repeated in same batch
                results.append((cid, "acknowledged", True))
            else:
                row = DiscoveryEvent(
                    user_id=user_id,
                    guest_session_id=guest_session_id,
                    event_type=ev["event_type"],
                    target_type=ev["target_type"],
                    target_id=ev["target_id"],
                    product_id=ev.get("product_id"),
                    surface=ev["surface"],
                    position=ev.get("position"),
                    client_event_id=cid,
                    payload_hash=phash,
                    metadata_=ev.get("metadata", {}),
                    client_occurred_at=ev["client_occurred_at"],
                )
                rows_to_insert.append(row)
                already_handled_in_batch.add(cid)
                results.append((cid, "accepted", False))

        if rows_to_insert:
            try:
                for row in rows_to_insert:
                    self._session.add(row)
                self._session.commit()
            except IntegrityError:
                self._session.rollback()
                # A concurrent insert took place for one of these events
                # Re-check database state to determine if it was identical replay or conflicting payload
                stmt = select(
                    DiscoveryEvent.client_event_id, DiscoveryEvent.payload_hash
                ).where(
                    identity_clause,
                    DiscoveryEvent.client_event_id.in_(client_event_ids),
                )
                concurrent_rows = dict(self._session.execute(stmt).all())
                for ev in events:
                    cid = ev["client_event_id"]
                    if cid in concurrent_rows:
                        if concurrent_rows[cid] != ev["payload_hash"]:
                            raise ApiError(
                                status_code=409,
                                code="CONFLICT",
                                message="Event ID collision with conflicting payload.",
                                details={
                                    "kind": "duplicate_event_id_conflict",
                                    "eventId": str(cid),
                                },
                            )
                # If concurrent rows are identical, update results to reflect replayed status
                updated_results: list[tuple[UUID, str, bool]] = []
                for cid, status, replayed in results:
                    if (
                        cid in concurrent_rows
                        and concurrent_rows[cid] == seen_batch_ids.get(cid)
                    ):
                        updated_results.append((cid, "acknowledged", True))
                    else:
                        updated_results.append((cid, status, replayed))
                return updated_results

        return results


_TRYON_QUOTA_LOCK_NAMESPACE = "tryon_job_quota"
_TRYON_GLOBAL_QUOTA_LOCK_NAMESPACE = "tryon_job_global_quota"


def _get_tryon_quota_lock_key(user_id: UUID) -> int:
    """Derive a stable namespaced signed 64-bit integer for per-user try-on quota locking."""
    digest = hashlib.sha256(
        f"{_TRYON_QUOTA_LOCK_NAMESPACE}:{user_id}".encode("utf-8")
    ).digest()
    return int.from_bytes(digest[:8], byteorder="big", signed=True)


def _get_tryon_global_quota_lock_key() -> int:
    """Derive a stable signed 64-bit integer for global try-on concurrency admission."""
    digest = hashlib.sha256(
        _TRYON_GLOBAL_QUOTA_LOCK_NAMESPACE.encode("utf-8")
    ).digest()
    return int.from_bytes(digest[:8], byteorder="big", signed=True)


class TryOnJobRepositorySQL:
    """SQLAlchemy implementation of TryOnJobRepository (OW-1 owner-scoped)."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def _to_record(self, row: TryOnJobModel) -> TryOnJobRecord:
        gids = tuple(row.garment_ids) if isinstance(row.garment_ids, (list, tuple)) else ()
        return TryOnJobRecord(
            id=row.id,
            user_id=row.user_id,
            outfit_source=row.outfit_source,
            garment_id=row.garment_id,
            garment_ids=gids,
            provider=row.provider,
            status=row.status,
            consent_version=row.consent_version,
            consent_accepted_at=row.consent_accepted_at,
            created_at=row.created_at,
            updated_at=row.updated_at,
            person_media_ref=row.person_media_ref,
            result_media_ref=row.result_media_ref,
            idempotency_key=row.idempotency_key,
            request_fingerprint=row.request_fingerprint,
            error_code=row.error_code,
            error_message=row.error_message,
            retry_count=row.retry_count,
            retry_of_job_id=row.retry_of_job_id,
            processing_started_at=row.processing_started_at,
            completed_at=row.completed_at,
            worker_id=row.worker_id,
            lease_token=row.lease_token,
            lease_expires_at=row.lease_expires_at,
        )

    def _is_postgres(self) -> bool:
        try:
            bind = self._session.get_bind()
            return bind is not None and bind.dialect.name == "postgresql"
        except Exception:
            return False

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
        worker_id: Optional[str] = None,
        lease_expires_at: Optional[datetime] = None,
    ) -> TryOnJobRecord:
        row = TryOnJobModel(
            id=job_id,
            user_id=user_id,
            outfit_source=outfit_source,
            garment_id=garment_id,
            garment_ids=garment_ids,
            provider=provider,
            status=status,
            consent_version=consent_version,
            consent_accepted_at=consent_accepted_at,
            person_media_ref=person_media_ref,
            idempotency_key=idempotency_key,
            request_fingerprint=request_fingerprint,
            worker_id=worker_id,
            lease_expires_at=lease_expires_at,
        )
        self._session.add(row)
        self._session.commit()
        self._session.refresh(row)
        return self._to_record(row)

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
        global_concurrent_limit: int = 10,
        worker_id: Optional[str] = None,
        lease_expires_at: Optional[datetime] = None,
    ) -> tuple[TryOnJobRecord, bool]:
        """Atomically verify idempotency and daily/per-user/global concurrency quotas."""
        from app.api.errors import conflict, rate_limited
        from app.telemetry.metrics import get_metrics_collector

        is_postgres = False
        try:
            bind = self._session.get_bind()
            if bind is not None and bind.dialect.name == "postgresql":
                is_postgres = True
        except Exception:
            is_postgres = False

        lock_key = _get_tryon_quota_lock_key(user_id)
        global_lock_key = _get_tryon_global_quota_lock_key()

        try:
            if is_postgres:
                self._session.execute(text("SET LOCAL lock_timeout = '3s'"))
                self._session.execute(
                    text("SELECT pg_advisory_xact_lock(:lock_key)"),
                    {"lock_key": lock_key},
                )

            existing = self.find_by_idempotency_key(
                user_id=user_id,
                idempotency_key=idempotency_key,
            )
            if existing is not None:
                if existing.request_fingerprint != request_fingerprint:
                    self._session.rollback()
                    raise conflict(kind="idempotency_key_reuse")
                self._session.rollback()
                return existing, False

            used = self.count_today_jobs(user_id=user_id, day=day)
            if used >= daily_quota:
                self._session.rollback()
                get_metrics_collector().record_tryon_quota_rejection("daily_quota")
                raise rate_limited()

            active_count = self.count_active_jobs(user_id=user_id)
            if active_count >= concurrent_limit:
                self._session.rollback()
                get_metrics_collector().record_tryon_quota_rejection("user_concurrency")
                raise rate_limited()

            if is_postgres:
                self._session.execute(
                    text("SELECT pg_advisory_xact_lock(:global_lock_key)"),
                    {"global_lock_key": global_lock_key},
                )

            global_active = self.count_all_active_jobs()
            if global_active >= global_concurrent_limit:
                self._session.rollback()
                get_metrics_collector().record_tryon_quota_rejection("global_concurrency")
                raise rate_limited(retry_after_s=10)

            row = TryOnJobModel(
                id=job_id,
                user_id=user_id,
                outfit_source=outfit_source,
                garment_id=garment_id,
                garment_ids=garment_ids,
                provider=provider,
                status=status,
                consent_version=consent_version,
                consent_accepted_at=consent_accepted_at,
                person_media_ref=person_media_ref,
                idempotency_key=idempotency_key,
                request_fingerprint=request_fingerprint,
                worker_id=worker_id,
                lease_expires_at=lease_expires_at,
            )
            self._session.add(row)
            self._session.commit()
            self._session.refresh(row)
            return self._to_record(row), True
        except OperationalError as exc:
            self._session.rollback()
            pgcode = getattr(exc.orig, "pgcode", None) or getattr(exc.orig, "sqlstate", None)
            if pgcode == "55P03" or "lock_timeout" in str(exc).lower():
                get_metrics_collector().record_tryon_quota_rejection("lock_timeout")
                raise rate_limited(retry_after_s=5)
            raise
        except IntegrityError:
            self._session.rollback()
            existing = self.find_by_idempotency_key(
                user_id=user_id,
                idempotency_key=idempotency_key,
            )
            if existing is not None:
                if existing.request_fingerprint != request_fingerprint:
                    raise conflict(kind="idempotency_key_reuse")
                return existing, False
            raise

    def get_by_id(
        self,
        *,
        user_id: UUID,
        job_id: UUID,
    ) -> Optional[TryOnJobRecord]:
        row = self._session.execute(
            select(TryOnJobModel)
            .where(
                TryOnJobModel.id == job_id,
                TryOnJobModel.user_id == user_id,
            )
            .execution_options(populate_existing=True)
        ).scalar_one_or_none()
        return self._to_record(row) if row else None

    def update_status(
        self,
        *,
        job_id: UUID,
        status: str,
        processing_started_at: Optional[datetime] = None,
        completed_at: Optional[datetime] = None,
        expected_lease_token: Optional[UUID] = None,
    ) -> Optional[TryOnJobRecord]:
        if expected_lease_token is not None:
            values: dict[str, Any] = {"status": status}
            if processing_started_at is not None:
                values["processing_started_at"] = processing_started_at
            if completed_at is not None:
                values["completed_at"] = completed_at
            if status in ("completed", "cancelled", "failed"):
                values["worker_id"] = None
                values["lease_token"] = None
                values["lease_expires_at"] = None
            res = self._session.execute(
                update(TryOnJobModel)
                .where(
                    TryOnJobModel.id == job_id,
                    TryOnJobModel.lease_token == expected_lease_token,
                    TryOnJobModel.status.notin_(["completed", "cancelled"]),
                )
                .values(**values)
            )
            if (res.rowcount or 0) == 0:
                self._session.rollback()
                return None
            self._session.commit()
            row = self._session.execute(
                select(TryOnJobModel)
                .where(TryOnJobModel.id == job_id)
                .execution_options(populate_existing=True)
            ).scalar_one_or_none()
            return self._to_record(row) if row else None

        row = self._session.execute(
            select(TryOnJobModel)
            .where(TryOnJobModel.id == job_id)
            .execution_options(populate_existing=True)
        ).scalar_one_or_none()
        if not row:
            return None
        # Stale worker protection: terminal jobs cannot be moved back to queued or processing
        if row.status in ("completed", "cancelled") and status in ("queued", "processing"):
            return self._to_record(row)
        row.status = status
        if processing_started_at is not None:
            row.processing_started_at = processing_started_at
        if completed_at is not None:
            row.completed_at = completed_at
        if status in ("completed", "cancelled", "failed"):
            row.worker_id = None
            row.lease_token = None
            row.lease_expires_at = None
        self._session.commit()
        self._session.refresh(row)
        return self._to_record(row)

    def update_result(
        self,
        *,
        job_id: UUID,
        result_media_ref: dict[str, Any],
        completed_at: datetime,
        expected_lease_token: Optional[UUID] = None,
    ) -> Optional[TryOnJobRecord]:
        if expected_lease_token is not None:
            res = self._session.execute(
                update(TryOnJobModel)
                .where(
                    TryOnJobModel.id == job_id,
                    TryOnJobModel.status == "processing",
                    TryOnJobModel.lease_token == expected_lease_token,
                )
                .values(
                    status="completed",
                    result_media_ref=result_media_ref,
                    completed_at=completed_at,
                    worker_id=None,
                    lease_token=None,
                    lease_expires_at=None,
                )
            )
            if (res.rowcount or 0) == 0:
                self._session.rollback()
                return None
            self._session.commit()
            row = self._session.execute(
                select(TryOnJobModel)
                .where(TryOnJobModel.id == job_id)
                .execution_options(populate_existing=True)
            ).scalar_one_or_none()
            return self._to_record(row) if row else None

        row = self._session.execute(
            select(TryOnJobModel)
            .where(TryOnJobModel.id == job_id)
            .execution_options(populate_existing=True)
        ).scalar_one_or_none()
        if not row:
            return None
        # Cancelled or failed jobs cannot later become completed (stale worker protection)
        if row.status in ("cancelled", "completed", "failed"):
            return self._to_record(row)
        row.status = "completed"
        row.result_media_ref = result_media_ref
        row.completed_at = completed_at
        row.worker_id = None
        row.lease_token = None
        row.lease_expires_at = None
        self._session.commit()
        self._session.refresh(row)
        return self._to_record(row)

    def update_failure(
        self,
        *,
        job_id: UUID,
        error_code: str,
        error_message: str,
        completed_at: datetime,
        expected_lease_token: Optional[UUID] = None,
    ) -> Optional[TryOnJobRecord]:
        if expected_lease_token is not None:
            res = self._session.execute(
                update(TryOnJobModel)
                .where(
                    TryOnJobModel.id == job_id,
                    TryOnJobModel.status == "processing",
                    TryOnJobModel.lease_token == expected_lease_token,
                )
                .values(
                    status="failed",
                    error_code=error_code,
                    error_message=error_message,
                    completed_at=completed_at,
                    worker_id=None,
                    lease_token=None,
                    lease_expires_at=None,
                )
            )
            if (res.rowcount or 0) == 0:
                self._session.rollback()
                return None
            self._session.commit()
            row = self._session.execute(
                select(TryOnJobModel)
                .where(TryOnJobModel.id == job_id)
                .execution_options(populate_existing=True)
            ).scalar_one_or_none()
            return self._to_record(row) if row else None

        row = self._session.execute(
            select(TryOnJobModel)
            .where(TryOnJobModel.id == job_id)
            .execution_options(populate_existing=True)
        ).scalar_one_or_none()
        if not row:
            return None
        # Completed or cancelled jobs cannot be overwritten by delayed worker failures
        if row.status in ("completed", "cancelled"):
            return self._to_record(row)
        row.status = "failed"
        row.error_code = error_code
        row.error_message = error_message
        row.completed_at = completed_at
        row.worker_id = None
        row.lease_token = None
        row.lease_expires_at = None
        self._session.commit()
        self._session.refresh(row)
        return self._to_record(row)

    def update_retry(
        self,
        *,
        job_id: UUID,
        retry_count: int,
        status: str = "queued",
        worker_id: Optional[str] = None,
        lease_expires_at: Optional[datetime] = None,
    ) -> Optional[TryOnJobRecord]:
        res = self._session.execute(
            update(TryOnJobModel)
            .where(
                TryOnJobModel.id == job_id,
                TryOnJobModel.status.in_(["failed", "cancelled"]),
            )
            .values(
                retry_count=retry_count,
                status=status,
                error_code=None,
                error_message=None,
                processing_started_at=None,
                completed_at=None,
                worker_id=worker_id,
                lease_token=None,
                lease_expires_at=lease_expires_at,
            )
        )
        if (res.rowcount or 0) == 0:
            self._session.rollback()
            return None
        self._session.commit()
        row = self._session.execute(
            select(TryOnJobModel)
            .where(TryOnJobModel.id == job_id)
            .execution_options(populate_existing=True)
        ).scalar_one_or_none()
        return self._to_record(row) if row else None

    def claim_queued_job(
        self,
        *,
        job_id: UUID,
        processing_started_at: datetime,
        worker_id: Optional[str] = None,
        lease_token: Optional[UUID] = None,
        lease_seconds: int = 60,
    ) -> bool:
        """Atomically claim a queued job for processing (returns False if already claimed/terminal)."""
        if self._is_postgres():
            lease_exp_expr: Any = func.clock_timestamp() + text("make_interval(secs => :lease_secs)")
            res = self._session.execute(
                update(TryOnJobModel)
                .where(
                    TryOnJobModel.id == job_id,
                    TryOnJobModel.status == "queued",
                )
                .values(
                    status="processing",
                    processing_started_at=processing_started_at,
                    worker_id=worker_id,
                    lease_token=lease_token,
                    lease_expires_at=lease_exp_expr,
                )
                .execution_options(synchronize_session=False),
                {"lease_secs": max(1, int(lease_seconds))},
            )
        else:
            from datetime import timedelta, timezone as _tz
            exp = datetime.now(_tz.utc) + timedelta(seconds=max(1, int(lease_seconds)))
            res = self._session.execute(
                update(TryOnJobModel)
                .where(
                    TryOnJobModel.id == job_id,
                    TryOnJobModel.status == "queued",
                )
                .values(
                    status="processing",
                    processing_started_at=processing_started_at,
                    worker_id=worker_id,
                    lease_token=lease_token,
                    lease_expires_at=exp,
                )
            )
        if (res.rowcount or 0) == 0:
            self._session.rollback()
            return False
        self._session.commit()
        return True

    def claim_processing_lease(
        self,
        *,
        job_id: UUID,
        worker_id: str,
        lease_token: UUID,
        lease_seconds: int = 60,
    ) -> bool:
        """Atomically claim or take over an unleased/expired processing job."""
        from sqlalchemy import or_

        if self._is_postgres():
            db_now = func.clock_timestamp()
            lease_exp_expr: Any = func.clock_timestamp() + text("make_interval(secs => :lease_secs)")
            res = self._session.execute(
                update(TryOnJobModel)
                .where(
                    TryOnJobModel.id == job_id,
                    TryOnJobModel.status == "processing",
                    or_(
                        TryOnJobModel.worker_id.is_(None),
                        TryOnJobModel.worker_id == worker_id,
                        TryOnJobModel.lease_expires_at.is_(None),
                        TryOnJobModel.lease_expires_at <= db_now,
                    ),
                )
                .values(
                    worker_id=worker_id,
                    lease_token=lease_token,
                    lease_expires_at=lease_exp_expr,
                )
                .execution_options(synchronize_session=False),
                {"lease_secs": max(1, int(lease_seconds))},
            )
        else:
            from datetime import timedelta, timezone as _tz
            now_utc = datetime.now(_tz.utc)
            exp = now_utc + timedelta(seconds=max(1, int(lease_seconds)))
            res = self._session.execute(
                update(TryOnJobModel)
                .where(
                    TryOnJobModel.id == job_id,
                    TryOnJobModel.status == "processing",
                    or_(
                        TryOnJobModel.worker_id.is_(None),
                        TryOnJobModel.worker_id == worker_id,
                        TryOnJobModel.lease_expires_at.is_(None),
                        TryOnJobModel.lease_expires_at <= now_utc,
                    ),
                )
                .values(
                    worker_id=worker_id,
                    lease_token=lease_token,
                    lease_expires_at=exp,
                )
            )
        if (res.rowcount or 0) == 0:
            self._session.rollback()
            return False
        self._session.commit()
        return True

    def renew_lease(
        self,
        *,
        job_id: UUID,
        worker_id: str,
        lease_token: UUID,
        lease_seconds: int = 60,
    ) -> bool:
        """Atomically extend an active processing lease if still owned and unexpired."""
        from sqlalchemy import or_

        if self._is_postgres():
            db_now = func.clock_timestamp()
            lease_exp_expr: Any = func.clock_timestamp() + text("make_interval(secs => :lease_secs)")
            res = self._session.execute(
                update(TryOnJobModel)
                .where(
                    TryOnJobModel.id == job_id,
                    TryOnJobModel.status == "processing",
                    TryOnJobModel.worker_id == worker_id,
                    TryOnJobModel.lease_token == lease_token,
                    or_(
                        TryOnJobModel.lease_expires_at.is_(None),
                        TryOnJobModel.lease_expires_at > db_now,
                    ),
                )
                .values(
                    lease_expires_at=lease_exp_expr,
                    updated_at=db_now,
                )
                .execution_options(synchronize_session=False),
                {"lease_secs": max(1, int(lease_seconds))},
            )
        else:
            from datetime import timedelta, timezone as _tz
            now_utc = datetime.now(_tz.utc)
            exp = now_utc + timedelta(seconds=max(1, int(lease_seconds)))
            res = self._session.execute(
                update(TryOnJobModel)
                .where(
                    TryOnJobModel.id == job_id,
                    TryOnJobModel.status == "processing",
                    TryOnJobModel.worker_id == worker_id,
                    TryOnJobModel.lease_token == lease_token,
                    or_(
                        TryOnJobModel.lease_expires_at.is_(None),
                        TryOnJobModel.lease_expires_at > now_utc,
                    ),
                )
                .values(
                    lease_expires_at=exp,
                    updated_at=now_utc,
                )
            )
        if (res.rowcount or 0) == 0:
            self._session.rollback()
            return False
        self._session.commit()
        return True

    def recover_abandoned_jobs(
        self,
        *,
        worker_id: Optional[str] = None,
        error_code: str = "INTERRUPTED_BY_RESTART",
        stale_older_than: Optional[datetime] = None,
        now: Optional[datetime] = None,
    ) -> list[tuple[TryOnJobRecord, str]]:
        """Atomically recover abandoned queued/processing jobs without touching live foreign leases.

        Returns list of (updated_record, prior_status) tuples.
        """
        from sqlalchemy import case, or_

        if self._is_postgres():
            db_now = now if now is not None else func.clock_timestamp()
            ownership_or_expired = [
                TryOnJobModel.lease_expires_at.is_(None),
                TryOnJobModel.lease_expires_at <= db_now,
            ]
            if worker_id is not None:
                ownership_or_expired.append(TryOnJobModel.worker_id == worker_id)

            conditions = [
                TryOnJobModel.status.in_(["queued", "processing"]),
                or_(*ownership_or_expired),
            ]
            if stale_older_than is not None:
                conditions.append(
                    func.coalesce(
                        TryOnJobModel.processing_started_at,
                        TryOnJobModel.updated_at,
                        TryOnJobModel.created_at,
                    )
                    <= stale_older_than
                )

            if error_code == "STALE_JOB_TIMEOUT":
                err_msg_expr: Any = "Job processing stalled and was safely closed. Please retry."
            else:
                err_msg_expr = case(
                    (
                        TryOnJobModel.status == "processing",
                        "Job processing was interrupted by server restart during inference. Please retry.",
                    ),
                    else_="Job processing was interrupted by server restart while queued. Please retry.",
                )

            # Capture prior status via a CTE or subquery? In PostgreSQL UPDATE ... RETURNING returns NEW values.
            # We can use a CTE with FOR UPDATE SKIP LOCKED to capture prior status atomically!
            cte = (
                select(
                    TryOnJobModel.id.label("target_id"),
                    TryOnJobModel.status.label("prior_status"),
                )
                .where(*conditions)
                .with_for_update(skip_locked=True)
                .cte("abandoned_targets")
            )
            stmt = (
                update(TryOnJobModel)
                .where(TryOnJobModel.id == cte.c.target_id)
                .values(
                    status="failed",
                    error_code=error_code,
                    error_message=err_msg_expr,
                    completed_at=db_now,
                    worker_id=None,
                    lease_token=None,
                    lease_expires_at=None,
                    updated_at=db_now,
                )
                .returning(TryOnJobModel, cte.c.prior_status)
            )
            rows = self._session.execute(stmt).all()
            if not rows:
                self._session.rollback()
                return []
            self._session.commit()
            return [(self._to_record(r[0]), str(r[1])) for r in rows]

        # Non-PostgreSQL fallback
        from datetime import timezone as _tz
        current_time = now or datetime.now(_tz.utc)
        ownership_or_expired = [
            TryOnJobModel.lease_expires_at.is_(None),
            TryOnJobModel.lease_expires_at <= current_time,
        ]
        if worker_id is not None:
            ownership_or_expired.append(TryOnJobModel.worker_id == worker_id)
        conditions = [
            TryOnJobModel.status.in_(["queued", "processing"]),
            or_(*ownership_or_expired),
        ]
        if stale_older_than is not None:
            conditions.append(
                func.coalesce(
                    TryOnJobModel.processing_started_at,
                    TryOnJobModel.updated_at,
                    TryOnJobModel.created_at,
                )
                <= stale_older_than
            )
        rows = self._session.execute(select(TryOnJobModel).where(*conditions)).scalars().all()
        results: list[tuple[TryOnJobRecord, str]] = []
        for row in rows:
            prior_status = row.status
            row.status = "failed"
            row.error_code = error_code
            row.error_message = (
                "Job processing stalled and was safely closed. Please retry."
                if error_code == "STALE_JOB_TIMEOUT"
                else (
                    "Job processing was interrupted by server restart during inference. Please retry."
                    if prior_status == "processing"
                    else "Job processing was interrupted by server restart while queued. Please retry."
                )
            )
            row.completed_at = current_time
            row.worker_id = None
            row.lease_token = None
            row.lease_expires_at = None
            results.append((self._to_record(row), prior_status))
        if results:
            self._session.commit()
        return results

    def delete(
        self,
        *,
        user_id: UUID,
        job_id: UUID,
    ) -> bool:
        row = self._session.execute(
            select(TryOnJobModel).where(
                TryOnJobModel.id == job_id,
                TryOnJobModel.user_id == user_id,
            )
        ).scalar_one_or_none()
        if not row:
            return False
        self._session.delete(row)
        self._session.commit()
        return True

    def find_by_idempotency_key(
        self,
        *,
        user_id: UUID,
        idempotency_key: str,
    ) -> Optional[TryOnJobRecord]:
        row = self._session.execute(
            select(TryOnJobModel)
            .where(
                TryOnJobModel.user_id == user_id,
                TryOnJobModel.idempotency_key == idempotency_key,
            )
            .execution_options(populate_existing=True)
        ).scalar_one_or_none()
        return self._to_record(row) if row else None

    def find_by_status(
        self,
        *,
        status: str,
    ) -> list[TryOnJobRecord]:
        rows = (
            self._session.execute(
                select(TryOnJobModel).where(TryOnJobModel.status == status)
            )
            .scalars()
            .all()
        )
        return [self._to_record(row) for row in rows]

    def count_today_jobs(
        self,
        *,
        user_id: UUID,
        day: date,
    ) -> int:
        start = datetime.combine(day, time.min, tzinfo=timezone.utc)
        end_exclusive = start + timedelta(days=1)

        genlook_json = TryOnJobModel.person_media_ref["genlook"]
        refunded_text = genlook_json["refunded"].astext
        gen_id_text = genlook_json["generationId"].astext
        gen_status_text = genlook_json["generationStatus"].astext
        pending_key_text = genlook_json["pendingIdempotencyKey"].astext
        credits_text = genlook_json["creditsCharged"].astext

        cancelled_counts_clause = and_(
            or_(refunded_text.is_(None), refunded_text != "true"),
            or_(
                and_(
                    gen_id_text.isnot(None),
                    func.btrim(gen_id_text) != "",
                    or_(gen_status_text.is_(None), gen_status_text != "FAILED"),
                ),
                and_(
                    pending_key_text.isnot(None),
                    func.btrim(pending_key_text) != "",
                ),
                and_(
                    credits_text.isnot(None),
                    credits_text.op("~")(r"^[0-9]+(\.[0-9]+)?$"),
                    cast(credits_text, Float) > 0,
                ),
            ),
        )

        quota_eligible_clause = or_(
            TryOnJobModel.status.notin_(["failed", "cancelled"]),
            and_(
                TryOnJobModel.status == "failed",
                or_(
                    TryOnJobModel.error_code.is_(None),
                    TryOnJobModel.error_code.notin_(sorted(REFUNDED_TRYON_ERROR_CODES)),
                ),
            ),
            and_(
                TryOnJobModel.status == "cancelled",
                cancelled_counts_clause,
            ),
        )

        count = self._session.execute(
            select(func.count())
            .select_from(TryOnJobModel)
            .where(
                TryOnJobModel.user_id == user_id,
                TryOnJobModel.created_at >= start,
                TryOnJobModel.created_at < end_exclusive,
                quota_eligible_clause,
            )
        ).scalar_one()
        return int(count)

    def count_active_jobs(
        self,
        *,
        user_id: UUID,
    ) -> int:
        count = self._session.execute(
            select(func.count()).select_from(TryOnJobModel).where(
                TryOnJobModel.user_id == user_id,
                TryOnJobModel.status.in_(["queued", "processing"]),
            )
        ).scalar_one()
        return int(count)

    def count_all_active_jobs(self) -> int:
        count = self._session.execute(
            select(func.count()).select_from(TryOnJobModel).where(
                TryOnJobModel.status.in_(["queued", "processing"]),
            )
        ).scalar_one()
        return int(count)

    def find_stale_active_jobs(
        self,
        *,
        older_than: datetime,
    ) -> list[TryOnJobRecord]:
        rows = (
            self._session.execute(
                select(TryOnJobModel).where(
                    TryOnJobModel.status.in_(["queued", "processing"]),
                    func.coalesce(
                        TryOnJobModel.processing_started_at,
                        TryOnJobModel.updated_at,
                        TryOnJobModel.created_at,
                    )
                    <= older_than,
                )
            )
            .scalars()
            .all()
        )
        return [self._to_record(row) for row in rows]

    def find_expired_jobs(
        self,
        *,
        status: str,
        older_than: datetime,
    ) -> list[TryOnJobRecord]:
        rows = (
            self._session.execute(
                select(TryOnJobModel).where(
                    TryOnJobModel.status == status,
                    func.coalesce(TryOnJobModel.completed_at, TryOnJobModel.created_at) <= older_than,
                )
            )
            .scalars()
            .all()
        )
        return [self._to_record(row) for row in rows]

    def find_jobs_with_unpurged_person_photo(
        self,
        *,
        older_than: datetime,
    ) -> list[TryOnJobRecord]:
        rows = (
            self._session.execute(
                select(TryOnJobModel).where(
                    TryOnJobModel.person_media_ref.isnot(None),
                    TryOnJobModel.created_at <= older_than,
                )
            )
            .scalars()
            .all()
        )
        return [self._to_record(row) for row in rows]

    def clear_person_media_ref(
        self,
        *,
        job_id: UUID,
    ) -> bool:
        row = self._session.execute(
            select(TryOnJobModel).where(TryOnJobModel.id == job_id)
        ).scalar_one_or_none()
        if not row:
            return False
        row.person_media_ref = None
        self._session.commit()
        return True

    def update_person_media_ref(
        self,
        *,
        job_id: UUID,
        person_media_ref: dict[str, Any],
        expected_lease_token: Optional[UUID] = None,
    ) -> Optional[TryOnJobRecord]:
        if expected_lease_token is not None:
            res = self._session.execute(
                update(TryOnJobModel)
                .where(
                    TryOnJobModel.id == job_id,
                    TryOnJobModel.status == "processing",
                    TryOnJobModel.lease_token == expected_lease_token,
                )
                .values(person_media_ref=dict(person_media_ref))
            )
            if (res.rowcount or 0) == 0:
                self._session.rollback()
                return None
            self._session.commit()
            row = self._session.execute(
                select(TryOnJobModel)
                .where(TryOnJobModel.id == job_id)
                .execution_options(populate_existing=True)
            ).scalar_one_or_none()
            return self._to_record(row) if row else None

        row = self._session.execute(
            select(TryOnJobModel)
            .where(TryOnJobModel.id == job_id)
            .execution_options(populate_existing=True)
        ).scalar_one_or_none()
        if not row:
            return None
        row.person_media_ref = dict(person_media_ref)
        self._session.commit()
        self._session.refresh(row)
        return self._to_record(row)

    def find_reusable_genlook_image_id(
        self,
        *,
        user_id: UUID,
        person_digest: str,
        consent_version: str,
        min_created_at: datetime,
        now: datetime,
    ) -> Optional[str]:
        rows = (
            self._session.execute(
                select(TryOnJobModel)
                .where(
                    TryOnJobModel.user_id == user_id,
                    TryOnJobModel.provider == "genlook",
                    TryOnJobModel.consent_version == consent_version,
                    TryOnJobModel.person_media_ref.isnot(None),
                    TryOnJobModel.created_at >= min_created_at,
                )
                .order_by(TryOnJobModel.created_at.desc())
                .limit(10)
            )
            .scalars()
            .all()
        )
        for row in rows:
            if row.consent_accepted_at is None:
                continue
            ref = row.person_media_ref
            if not isinstance(ref, dict):
                continue
            if ref.get("contentHash") != person_digest:
                continue
            gl = ref.get("genlook")
            if not isinstance(gl, dict):
                continue
            image_id = gl.get("imageId")
            expires_raw = gl.get("imageExpiresAt")
            if not isinstance(image_id, str) or not image_id.strip():
                continue
            if not isinstance(expires_raw, str):
                continue
            try:
                expires_at = datetime.fromisoformat(expires_raw)
                if expires_at.tzinfo is None:
                    expires_at = expires_at.replace(tzinfo=timezone.utc)
                if expires_at > now:
                    return image_id.strip()
            except Exception:
                continue
        return None


class StylePreparationTaskRepositorySQL:
    """SQLAlchemy implementation of StylePreparationTaskRepository (Migration 0043)."""

    def __init__(self, db: Session) -> None:
        self._db = db

    @staticmethod
    def _to_record(row: StylePreparationTaskModel) -> StylePreparationTaskRecord:
        return StylePreparationTaskRecord(
            id=row.id,
            user_id=row.user_id,
            goal_id=row.goal_id,
            title=row.title,
            description=row.description,
            lifecycle_state=row.lifecycle_state,
            is_completed=row.is_completed,
            completed_at=row.completed_at,
            source=row.source,
            linked_resource_id=row.linked_resource_id,
            linked_resource_type=row.linked_resource_type,
            linked_resource_revision=row.linked_resource_revision,
            sort_order=row.sort_order,
            version=row.version,
            idempotency_key=row.idempotency_key,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    def list_for_user(
        self,
        *,
        user_id: UUID,
        goal_id: Optional[UUID] = None,
        include_archived: bool = False,
        limit: int = 500,
    ) -> list[StylePreparationTaskRecord]:
        stmt = select(StylePreparationTaskModel).where(
            StylePreparationTaskModel.user_id == user_id
        )
        if goal_id is not None:
            stmt = stmt.where(StylePreparationTaskModel.goal_id == goal_id)
        if not include_archived:
            stmt = stmt.where(StylePreparationTaskModel.lifecycle_state == "active")
        stmt = stmt.order_by(
            StylePreparationTaskModel.sort_order.asc(),
            StylePreparationTaskModel.created_at.asc(),
        ).limit(max(1, limit))
        rows = self._db.execute(stmt).scalars().all()
        return [self._to_record(r) for r in rows]

    def get_for_user(
        self,
        *,
        user_id: UUID,
        task_id: UUID,
    ) -> Optional[StylePreparationTaskRecord]:
        row = self._db.execute(
            select(StylePreparationTaskModel).where(
                StylePreparationTaskModel.id == task_id,
                StylePreparationTaskModel.user_id == user_id,
            )
        ).scalar_one_or_none()
        return self._to_record(row) if row is not None else None

    def get_by_idempotency_key(
        self,
        *,
        user_id: UUID,
        idempotency_key: str,
    ) -> Optional[StylePreparationTaskRecord]:
        row = self._db.execute(
            select(StylePreparationTaskModel).where(
                StylePreparationTaskModel.user_id == user_id,
                StylePreparationTaskModel.idempotency_key == idempotency_key,
            )
        ).scalar_one_or_none()
        return self._to_record(row) if row is not None else None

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
        now = datetime.now(timezone.utc)
        row = StylePreparationTaskModel(
            user_id=user_id,
            goal_id=goal_id,
            title=title,
            description=description,
            lifecycle_state="active",
            is_completed=False,
            completed_at=None,
            source=source,
            linked_resource_id=linked_resource_id,
            linked_resource_type=linked_resource_type,
            linked_resource_revision=linked_resource_revision,
            sort_order=sort_order,
            version=1,
            idempotency_key=idempotency_key,
            created_at=now,
            updated_at=now,
        )
        with self._db.begin_nested():
            self._db.add(row)
            self._db.flush()
        self._db.refresh(row)
        return self._to_record(row)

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
        values: dict[str, Any] = {
            "version": StylePreparationTaskModel.version + 1,
            "updated_at": datetime.now(timezone.utc),
        }
        if title is not None:
            values["title"] = title
        if description_set:
            values["description"] = description
        if lifecycle_state is not None:
            values["lifecycle_state"] = lifecycle_state
        if is_completed is not None:
            values["is_completed"] = is_completed
        if completed_at_set:
            values["completed_at"] = completed_at
        if sort_order is not None:
            values["sort_order"] = sort_order

        stmt = (
            update(StylePreparationTaskModel)
            .where(
                StylePreparationTaskModel.id == task_id,
                StylePreparationTaskModel.user_id == user_id,
                StylePreparationTaskModel.version == expected_version,
            )
            .values(**values)
            .returning(StylePreparationTaskModel)
        )
        row = self._db.execute(stmt).scalar_one_or_none()
        return self._to_record(row) if row is not None else None


class StyleRoutineRepositorySQL:
    """Owner-scoped SQL implementation of `StyleRoutineRepository`."""

    def __init__(self, db: Session) -> None:
        self._db = db

    @staticmethod
    def _to_record(row: StyleRoutineModel) -> StyleRoutineRecord:
        return StyleRoutineRecord(
            id=row.id,
            user_id=row.user_id,
            goal_id=row.goal_id,
            linked_resource_id=row.linked_resource_id,
            linked_resource_type=row.linked_resource_type,
            linked_resource_revision=row.linked_resource_revision,
            title=row.title,
            description=row.description,
            domain=row.domain,
            source=row.source,
            explicitly_accepted=row.explicitly_accepted,
            lifecycle_state=row.lifecycle_state,
            timezone=row.timezone,
            current_schedule_revision=row.current_schedule_revision,
            schedule_revisions=list(row.schedule_revisions or []),
            pause_periods=list(row.pause_periods or []),
            started_on=row.started_on,
            version=row.version,
            idempotency_key=row.idempotency_key,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    def list_for_user(
        self,
        *,
        user_id: UUID,
        include_archived: bool = False,
        limit: int = 500,
    ) -> list[StyleRoutineRecord]:
        stmt = select(StyleRoutineModel).where(StyleRoutineModel.user_id == user_id)
        if not include_archived:
            stmt = stmt.where(StyleRoutineModel.lifecycle_state != "archived")
        stmt = stmt.order_by(StyleRoutineModel.created_at.asc(), StyleRoutineModel.id.asc()).limit(max(1, limit))
        return [self._to_record(r) for r in self._db.execute(stmt).scalars().all()]

    def get_for_user(self, *, user_id: UUID, routine_id: UUID) -> Optional[StyleRoutineRecord]:
        stmt = select(StyleRoutineModel).where(
            StyleRoutineModel.id == routine_id,
            StyleRoutineModel.user_id == user_id,
        )
        row = self._db.execute(stmt).scalar_one_or_none()
        return self._to_record(row) if row is not None else None

    def get_for_update(self, *, user_id: UUID, routine_id: UUID) -> Optional[StyleRoutineRecord]:
        stmt = (
            select(StyleRoutineModel)
            .where(StyleRoutineModel.id == routine_id, StyleRoutineModel.user_id == user_id)
            .with_for_update()
        )
        row = self._db.execute(stmt).scalar_one_or_none()
        return self._to_record(row) if row is not None else None

    def get_by_idempotency_key(
        self, *, user_id: UUID, idempotency_key: str
    ) -> Optional[StyleRoutineRecord]:
        stmt = select(StyleRoutineModel).where(
            StyleRoutineModel.user_id == user_id,
            StyleRoutineModel.idempotency_key == idempotency_key,
        )
        row = self._db.execute(stmt).scalar_one_or_none()
        return self._to_record(row) if row is not None else None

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
        row = StyleRoutineModel(
            user_id=user_id,
            goal_id=goal_id,
            linked_resource_id=linked_resource_id,
            linked_resource_type=linked_resource_type,
            linked_resource_revision=linked_resource_revision,
            title=title,
            description=description,
            domain=domain,
            source=source,
            explicitly_accepted=explicitly_accepted,
            lifecycle_state="active",
            timezone=timezone_name,
            current_schedule_revision=1,
            schedule_revisions=schedule_revisions,
            pause_periods=[],
            started_on=started_on,
            version=1,
            idempotency_key=idempotency_key,
        )
        try:
            with self._db.begin_nested():
                self._db.add(row)
                self._db.flush()
            return self._to_record(row)
        except IntegrityError:
            if idempotency_key is not None:
                existing = self.get_by_idempotency_key(
                    user_id=user_id, idempotency_key=idempotency_key
                )
                if existing is not None:
                    return existing
            raise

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
        values: dict[str, Any] = {
            "version": StyleRoutineModel.version + 1,
            "updated_at": datetime.now(timezone.utc),
        }
        if title is not None:
            values["title"] = title
        if description_set:
            values["description"] = description
        if domain is not None:
            values["domain"] = domain
        if goal_id_set:
            values["goal_id"] = goal_id
        if lifecycle_state is not None:
            values["lifecycle_state"] = lifecycle_state
        if timezone_name is not None:
            values["timezone"] = timezone_name
        if current_schedule_revision is not None:
            values["current_schedule_revision"] = current_schedule_revision
        if schedule_revisions is not None:
            values["schedule_revisions"] = schedule_revisions
        if pause_periods is not None:
            values["pause_periods"] = pause_periods

        stmt = (
            update(StyleRoutineModel)
            .where(
                StyleRoutineModel.id == routine_id,
                StyleRoutineModel.user_id == user_id,
                StyleRoutineModel.version == expected_version,
            )
            .values(**values)
            .returning(StyleRoutineModel)
        )
        row = self._db.execute(stmt).scalar_one_or_none()
        return self._to_record(row) if row is not None else None


class StyleRoutineCheckInRepositorySQL:
    """Owner-scoped SQL implementation of `StyleRoutineCheckInRepository`."""

    def __init__(self, db: Session) -> None:
        self._db = db

    @staticmethod
    def _to_record(row: StyleRoutineCheckInModel) -> StyleRoutineCheckInRecord:
        return StyleRoutineCheckInRecord(
            id=row.id,
            user_id=row.user_id,
            routine_id=row.routine_id,
            scheduled_date=row.scheduled_date,
            schedule_revision=row.schedule_revision,
            status=row.status,
            completed_at=row.completed_at,
            corrected_at=row.corrected_at,
            correction_reason=row.correction_reason,
            version=row.version,
            idempotency_key=row.idempotency_key,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    def list_for_routine(
        self,
        *,
        user_id: UUID,
        routine_id: UUID,
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> list[StyleRoutineCheckInRecord]:
        stmt = (
            select(StyleRoutineCheckInModel)
            .where(
                StyleRoutineCheckInModel.user_id == user_id,
                StyleRoutineCheckInModel.routine_id == routine_id,
            )
            .order_by(StyleRoutineCheckInModel.scheduled_date.desc())
        )
        if offset > 0:
            stmt = stmt.offset(offset)
        if limit is not None:
            stmt = stmt.limit(limit)
        return [self._to_record(r) for r in self._db.execute(stmt).scalars().all()]

    def list_for_user(self, *, user_id: UUID, limit: int = 1000) -> list[StyleRoutineCheckInRecord]:
        stmt = (
            select(StyleRoutineCheckInModel)
            .where(StyleRoutineCheckInModel.user_id == user_id)
            .order_by(StyleRoutineCheckInModel.scheduled_date.desc())
            .limit(max(1, limit))
        )
        return [self._to_record(r) for r in self._db.execute(stmt).scalars().all()]

    def get_for_date(
        self, *, user_id: UUID, routine_id: UUID, scheduled_date: date
    ) -> Optional[StyleRoutineCheckInRecord]:
        stmt = select(StyleRoutineCheckInModel).where(
            StyleRoutineCheckInModel.user_id == user_id,
            StyleRoutineCheckInModel.routine_id == routine_id,
            StyleRoutineCheckInModel.scheduled_date == scheduled_date,
        )
        row = self._db.execute(stmt).scalar_one_or_none()
        return self._to_record(row) if row is not None else None

    def get_by_idempotency_key(
        self, *, user_id: UUID, idempotency_key: str
    ) -> Optional[StyleRoutineCheckInRecord]:
        stmt = select(StyleRoutineCheckInModel).where(
            StyleRoutineCheckInModel.user_id == user_id,
            StyleRoutineCheckInModel.idempotency_key == idempotency_key,
        )
        row = self._db.execute(stmt).scalar_one_or_none()
        return self._to_record(row) if row is not None else None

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
        existing = self.get_for_date(
            user_id=user_id, routine_id=routine_id, scheduled_date=scheduled_date
        )
        if existing is not None:
            stmt = (
                update(StyleRoutineCheckInModel)
                .where(
                    StyleRoutineCheckInModel.id == existing.id,
                    StyleRoutineCheckInModel.user_id == user_id,
                )
                .values(
                    status=status,
                    completed_at=completed_at,
                    corrected_at=corrected_at,
                    correction_reason=correction_reason,
                    idempotency_key=idempotency_key or existing.idempotency_key,
                    version=StyleRoutineCheckInModel.version + 1,
                    updated_at=datetime.now(timezone.utc),
                )
                .returning(StyleRoutineCheckInModel)
            )
            row = self._db.execute(stmt).scalar_one()
            return self._to_record(row)

        row = StyleRoutineCheckInModel(
            user_id=user_id,
            routine_id=routine_id,
            scheduled_date=scheduled_date,
            schedule_revision=schedule_revision,
            status=status,
            completed_at=completed_at,
            corrected_at=corrected_at,
            correction_reason=correction_reason,
            version=1,
            idempotency_key=idempotency_key,
        )
        try:
            with self._db.begin_nested():
                self._db.add(row)
                self._db.flush()
            return self._to_record(row)
        except IntegrityError:
            if idempotency_key is not None:
                by_key = self.get_by_idempotency_key(
                    user_id=user_id, idempotency_key=idempotency_key
                )
                if by_key is not None:
                    return by_key
            existing_after = self.get_for_date(
                user_id=user_id, routine_id=routine_id, scheduled_date=scheduled_date
            )
            if existing_after is not None:
                return existing_after
            raise


class StyleChallengeRepositorySQL:
    """Owner-scoped SQL implementation of `StyleChallengeRepository`."""

    def __init__(self, db: Session) -> None:
        self._db = db

    @staticmethod
    def _to_record(row: StyleChallengeModel) -> StyleChallengeRecord:
        return StyleChallengeRecord(
            id=row.id,
            user_id=row.user_id,
            challenge_key=row.challenge_key,
            challenge_revision=row.challenge_revision,
            title=row.title,
            domain=row.domain,
            status=row.status,
            explicitly_accepted=row.explicitly_accepted,
            goal_id=row.goal_id,
            linked_resource_id=row.linked_resource_id,
            linked_resource_type=row.linked_resource_type,
            linked_resource_revision=row.linked_resource_revision,
            activities_state=list(row.activities_state or []),
            progress_completed=row.progress_completed,
            progress_total=row.progress_total,
            customer_confirmation_note=row.customer_confirmation_note,
            accepted_at=row.accepted_at,
            paused_at=row.paused_at,
            completed_at=row.completed_at,
            withdrawn_at=row.withdrawn_at,
            version=row.version,
            idempotency_key=row.idempotency_key,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    def list_for_user(self, *, user_id: UUID, limit: int = 500) -> list[StyleChallengeRecord]:
        stmt = (
            select(StyleChallengeModel)
            .where(StyleChallengeModel.user_id == user_id)
            .order_by(StyleChallengeModel.created_at.desc())
            .limit(max(1, limit))
        )
        return [self._to_record(row) for row in self._db.execute(stmt).scalars().all()]

    def get_for_user(
        self, *, user_id: UUID, challenge_id: UUID, for_update: bool = False
    ) -> Optional[StyleChallengeRecord]:
        stmt = select(StyleChallengeModel).where(
            StyleChallengeModel.id == challenge_id,
            StyleChallengeModel.user_id == user_id,
        )
        if for_update:
            stmt = stmt.with_for_update()
        row = self._db.execute(stmt).scalar_one_or_none()
        return self._to_record(row) if row is not None else None

    def get_by_idempotency_key(
        self, *, user_id: UUID, idempotency_key: str
    ) -> Optional[StyleChallengeRecord]:
        stmt = select(StyleChallengeModel).where(
            StyleChallengeModel.user_id == user_id,
            StyleChallengeModel.idempotency_key == idempotency_key,
        )
        row = self._db.execute(stmt).scalar_one_or_none()
        return self._to_record(row) if row is not None else None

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
        row = StyleChallengeModel(
            user_id=user_id,
            challenge_key=challenge_key,
            challenge_revision=challenge_revision,
            title=title,
            domain=domain,
            status=status,
            explicitly_accepted=explicitly_accepted,
            goal_id=goal_id,
            linked_resource_id=linked_resource_id,
            linked_resource_type=linked_resource_type,
            linked_resource_revision=linked_resource_revision,
            activities_state=activities_state,
            progress_completed=progress_completed,
            progress_total=progress_total,
            accepted_at=accepted_at,
            withdrawn_at=withdrawn_at,
            version=1,
            idempotency_key=idempotency_key,
        )
        try:
            with self._db.begin_nested():
                self._db.add(row)
                self._db.flush()
            return self._to_record(row)
        except IntegrityError:
            if idempotency_key is not None:
                existing = self.get_by_idempotency_key(
                    user_id=user_id, idempotency_key=idempotency_key
                )
                if existing is not None:
                    return existing
            raise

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
        values: dict[str, Any] = {
            "version": StyleChallengeModel.version + 1,
            "updated_at": func.now(),
        }
        if status is not None:
            values["status"] = status
        if explicitly_accepted is not None:
            values["explicitly_accepted"] = explicitly_accepted
        if activities_state is not None:
            values["activities_state"] = activities_state
        if progress_completed is not None:
            values["progress_completed"] = progress_completed
        if customer_confirmation_note is not None:
            values["customer_confirmation_note"] = customer_confirmation_note
        if accepted_at is not None:
            values["accepted_at"] = accepted_at
        if paused_at is not None:
            values["paused_at"] = paused_at
        if completed_at is not None:
            values["completed_at"] = completed_at
        if withdrawn_at is not None:
            values["withdrawn_at"] = withdrawn_at

        stmt = (
            update(StyleChallengeModel)
            .where(
                StyleChallengeModel.id == challenge_id,
                StyleChallengeModel.user_id == user_id,
                StyleChallengeModel.version == expected_version,
            )
            .values(**values)
            .returning(StyleChallengeModel)
        )
        row = self._db.execute(stmt).scalar_one_or_none()
        return self._to_record(row) if row is not None else None


class StyleRealWorldActionRepositorySQL:
    """Owner-scoped SQL implementation of `StyleRealWorldActionRepository`."""

    def __init__(self, db: Session) -> None:
        self._db = db

    @staticmethod
    def _to_record(row: StyleRealWorldActionModel) -> StyleRealWorldActionRecord:
        return StyleRealWorldActionRecord(
            id=row.id,
            user_id=row.user_id,
            action_type=row.action_type,
            title=row.title,
            goal_id=row.goal_id,
            challenge_id=row.challenge_id,
            decision_id=row.decision_id,
            linked_resource_id=row.linked_resource_id,
            linked_resource_type=row.linked_resource_type,
            linked_resource_revision=row.linked_resource_revision,
            occurred_on=row.occurred_on,
            date_precision=row.date_precision,
            approximate_period=row.approximate_period,
            explicitly_confirmed=row.explicitly_confirmed,
            source=row.source,
            lifecycle_state=row.lifecycle_state,
            correction_reason=row.correction_reason,
            corrected_at=row.corrected_at,
            withdrawn_at=row.withdrawn_at,
            recorded_at=row.recorded_at,
            version=row.version,
            idempotency_key=row.idempotency_key,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    def list_for_user(
        self, *, user_id: UUID, include_withdrawn: bool = True, limit: int = 500
    ) -> list[StyleRealWorldActionRecord]:
        stmt = select(StyleRealWorldActionModel).where(
            StyleRealWorldActionModel.user_id == user_id
        )
        if not include_withdrawn:
            stmt = stmt.where(StyleRealWorldActionModel.lifecycle_state != "withdrawn")
        stmt = stmt.order_by(StyleRealWorldActionModel.recorded_at.desc()).limit(max(1, limit))
        return [self._to_record(row) for row in self._db.execute(stmt).scalars().all()]

    def get_for_user(
        self, *, user_id: UUID, action_id: UUID, for_update: bool = False
    ) -> Optional[StyleRealWorldActionRecord]:
        stmt = select(StyleRealWorldActionModel).where(
            StyleRealWorldActionModel.id == action_id,
            StyleRealWorldActionModel.user_id == user_id,
        )
        if for_update:
            stmt = stmt.with_for_update()
        row = self._db.execute(stmt).scalar_one_or_none()
        return self._to_record(row) if row is not None else None

    def get_by_idempotency_key(
        self, *, user_id: UUID, idempotency_key: str
    ) -> Optional[StyleRealWorldActionRecord]:
        stmt = select(StyleRealWorldActionModel).where(
            StyleRealWorldActionModel.user_id == user_id,
            StyleRealWorldActionModel.idempotency_key == idempotency_key,
        )
        row = self._db.execute(stmt).scalar_one_or_none()
        return self._to_record(row) if row is not None else None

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
        row = StyleRealWorldActionModel(
            user_id=user_id,
            action_type=action_type,
            title=title,
            goal_id=goal_id,
            challenge_id=challenge_id,
            decision_id=decision_id,
            linked_resource_id=linked_resource_id,
            linked_resource_type=linked_resource_type,
            linked_resource_revision=linked_resource_revision,
            occurred_on=occurred_on,
            date_precision=date_precision,
            approximate_period=approximate_period,
            explicitly_confirmed=explicitly_confirmed,
            source=source,
            lifecycle_state="active",
            version=1,
            idempotency_key=idempotency_key,
        )
        try:
            with self._db.begin_nested():
                self._db.add(row)
                self._db.flush()
            return self._to_record(row)
        except IntegrityError:
            if idempotency_key is not None:
                existing = self.get_by_idempotency_key(
                    user_id=user_id, idempotency_key=idempotency_key
                )
                if existing is not None:
                    return existing
            raise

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
        clear_approximate_period: bool = False,
        lifecycle_state: Optional[str] = None,
        correction_reason: Optional[str] = None,
        corrected_at: Optional[datetime] = None,
        withdrawn_at: Optional[datetime] = None,
    ) -> Optional[StyleRealWorldActionRecord]:
        values: dict[str, Any] = {
            "version": StyleRealWorldActionModel.version + 1,
            "updated_at": func.now(),
        }
        if title is not None:
            values["title"] = title
        if clear_occurred_on:
            values["occurred_on"] = None
        elif occurred_on is not None:
            values["occurred_on"] = occurred_on
        if date_precision is not None:
            values["date_precision"] = date_precision
        if clear_approximate_period:
            values["approximate_period"] = None
        elif approximate_period is not None:
            values["approximate_period"] = approximate_period
        if lifecycle_state is not None:
            values["lifecycle_state"] = lifecycle_state
        if correction_reason is not None:
            values["correction_reason"] = correction_reason
        if corrected_at is not None:
            values["corrected_at"] = corrected_at
        if withdrawn_at is not None:
            values["withdrawn_at"] = withdrawn_at

        stmt = (
            update(StyleRealWorldActionModel)
            .where(
                StyleRealWorldActionModel.id == action_id,
                StyleRealWorldActionModel.user_id == user_id,
                StyleRealWorldActionModel.version == expected_version,
            )
            .values(**values)
            .returning(StyleRealWorldActionModel)
        )
        row = self._db.execute(stmt).scalar_one_or_none()
        return self._to_record(row) if row is not None else None


class StyleOutcomeRepositorySQL:
    """Owner-scoped SQL implementation of `StyleOutcomeRepository`."""

    def __init__(self, db: Session) -> None:
        self._db = db

    @staticmethod
    def _to_record(row: StyleOutcomeModel) -> StyleOutcomeRecordData:
        return StyleOutcomeRecordData(
            id=row.id,
            user_id=row.user_id,
            action_id=row.action_id,
            outcome=row.outcome,
            feedback_note=row.feedback_note,
            purpose=row.purpose,
            provenance=row.provenance,
            lifecycle_state=row.lifecycle_state,
            correction_reason=row.correction_reason,
            corrected_at=row.corrected_at,
            withdrawn_at=row.withdrawn_at,
            recorded_at=row.recorded_at,
            version=row.version,
            idempotency_key=row.idempotency_key,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    def list_for_user(self, *, user_id: UUID, limit: int = 500) -> list[StyleOutcomeRecordData]:
        stmt = (
            select(StyleOutcomeModel)
            .where(StyleOutcomeModel.user_id == user_id)
            .order_by(StyleOutcomeModel.recorded_at.desc())
            .limit(max(1, limit))
        )
        return [self._to_record(row) for row in self._db.execute(stmt).scalars().all()]

    def get_for_user(
        self, *, user_id: UUID, outcome_id: UUID, for_update: bool = False
    ) -> Optional[StyleOutcomeRecordData]:
        stmt = select(StyleOutcomeModel).where(
            StyleOutcomeModel.id == outcome_id,
            StyleOutcomeModel.user_id == user_id,
        )
        if for_update:
            stmt = stmt.with_for_update()
        row = self._db.execute(stmt).scalar_one_or_none()
        return self._to_record(row) if row is not None else None

    def get_active_for_action(
        self, *, user_id: UUID, action_id: UUID
    ) -> Optional[StyleOutcomeRecordData]:
        stmt = select(StyleOutcomeModel).where(
            StyleOutcomeModel.user_id == user_id,
            StyleOutcomeModel.action_id == action_id,
            StyleOutcomeModel.lifecycle_state != "withdrawn",
        )
        row = self._db.execute(stmt).scalar_one_or_none()
        return self._to_record(row) if row is not None else None

    def get_by_idempotency_key(
        self, *, user_id: UUID, idempotency_key: str
    ) -> Optional[StyleOutcomeRecordData]:
        stmt = select(StyleOutcomeModel).where(
            StyleOutcomeModel.user_id == user_id,
            StyleOutcomeModel.idempotency_key == idempotency_key,
        )
        row = self._db.execute(stmt).scalar_one_or_none()
        return self._to_record(row) if row is not None else None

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
        row = StyleOutcomeModel(
            user_id=user_id,
            action_id=action_id,
            outcome=outcome,
            feedback_note=feedback_note,
            purpose=purpose,
            provenance=provenance,
            lifecycle_state="active",
            version=1,
            idempotency_key=idempotency_key,
        )
        try:
            with self._db.begin_nested():
                self._db.add(row)
                self._db.flush()
            return self._to_record(row)
        except IntegrityError:
            if idempotency_key is not None:
                existing = self.get_by_idempotency_key(
                    user_id=user_id, idempotency_key=idempotency_key
                )
                if existing is not None:
                    return existing
            raise

    def update(
        self,
        *,
        user_id: UUID,
        outcome_id: UUID,
        expected_version: int,
        outcome: Optional[str] = None,
        feedback_note: Optional[str] = None,
        clear_feedback_note: bool = False,
        lifecycle_state: Optional[str] = None,
        correction_reason: Optional[str] = None,
        corrected_at: Optional[datetime] = None,
        withdrawn_at: Optional[datetime] = None,
    ) -> Optional[StyleOutcomeRecordData]:
        values: dict[str, Any] = {
            "version": StyleOutcomeModel.version + 1,
            "updated_at": func.now(),
        }
        if outcome is not None:
            values["outcome"] = outcome
        if clear_feedback_note:
            values["feedback_note"] = None
        elif feedback_note is not None:
            values["feedback_note"] = feedback_note
        if lifecycle_state is not None:
            values["lifecycle_state"] = lifecycle_state
        if correction_reason is not None:
            values["correction_reason"] = correction_reason
        if corrected_at is not None:
            values["corrected_at"] = corrected_at
        if withdrawn_at is not None:
            values["withdrawn_at"] = withdrawn_at

        stmt = (
            update(StyleOutcomeModel)
            .where(
                StyleOutcomeModel.id == outcome_id,
                StyleOutcomeModel.user_id == user_id,
                StyleOutcomeModel.version == expected_version,
            )
            .values(**values)
            .returning(StyleOutcomeModel)
        )
        row = self._db.execute(stmt).scalar_one_or_none()
        return self._to_record(row) if row is not None else None




