"""SQLAlchemy ORM models — the minimal STEP-4 table subset for the first
vertical slice.

Tables (from `docs/database/TABLE_DEFINITIONS.md`):
- ``users``, ``user_state``        (current state, P0)
- ``looks``, ``run_types``, ``signal_types``  (system knowledge, K9.1)
- ``analysis_runs``                (append-only history, P2)
- ``saved_looks``                  (current state, immutable rows, P0)
- ``learning_signals``             (append-only history, P0)
- ``activity_days``                (streak history, P1, M10-A)
- ``wardrobe_wear_events``         (append-only history, P0)
- ``wardrobe_wear_groups``         (durable wear-action ledger, P0)
- ``wardrobe_categories``          (P0 vocabulary reference, K9.1)
- ``colors``                       (P0 vocabulary reference, K9.1)
- ``materials``                    (P0 vocabulary reference, K9.1)
- ``event_types``                  (M8 vocabulary reference, K9.1)
- ``user_events``                  (event calendar current state, P1, M8-A)
- ``collection_runs``              (discovery ingestion audit, D2)
- ``raw_source_records``          (verbatim source payload history, D2)
- ``products``                     (canonical normalized products, D2)
- ``product_source_map``           (product <-> source identity, D2)
- ``product_observations``         (append-only observation history, D5)

History tables are append-only at the role-grant level (PR-5); the only
permitted mutation of ``analysis_runs`` is the guarded completion write
(TRX-5), exposed via the ``complete_analysis_run`` SQL function.
"""

from __future__ import annotations

from datetime import date, datetime, time
from typing import Any, Optional
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    Time,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.attribute_history import (
    AttributeEventKind, AttributeHistoryEvidence, AttributeOutcome, AttributeReason,
    EvidenceLimitation,
)
from app.domain.facial_profile import ATTRIBUTE_STATUSES, EVIDENCE_QUALITIES
from app.domain.style_scalars import STYLE_PROFILE_DB_KEYS
from app.infrastructure.db.session import Base


class Users(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("char_length(display_name) BETWEEN 1 AND 100", name="ck_users_display_name_len"),
        UniqueConstraint("auth_provider", "auth_subject", name="uq_users_auth_pair"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    auth_provider: Mapped[str] = mapped_column(Text, nullable=False)
    auth_subject: Mapped[str] = mapped_column(Text, nullable=False)
    display_name: Mapped[str] = mapped_column(Text, nullable=False)
    # D-AUTH-1 — local email/password provider credential. Bcrypt hash of
    # the password (never the password itself); NULL for legacy dev rows
    # and non-password identities. The (provider, subject) UNIQUE pair
    # remains the account identity (BC-1); email accounts use
    # provider "email" with the normalized email as subject, so email
    # uniqueness is enforced by the existing pair constraint.
    password_hash: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # D-AUTH-1 — `POST /v1/auth/register` replay key (C-12): a retried
    # register with the same key returns the same account, never a
    # duplicate (M7 replay/conflict semantics for account creation).
    register_idempotency_key: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class UserSession(Base):
    """One device/session row — the R51 session/token store (D-AUTH-1).

    One `POST /v1/auth/register` or `/v1/auth/login` mints one row and
    one JWT (`jti` = this row id). `POST /v1/auth/logout` stamps
    `revoked_at`; revoked/expired rows never authenticate again.
    The bearer token itself is never stored — `token_digest` is the
    SHA-256 of the JWT. Account erasure cascades (TRX-8): deleting the
    user deletes every session, so all tokens die with the account.
    INSERT / SELECT / revoke-only; rows are never edited otherwise.
    """

    __tablename__ = "user_sessions"
    __table_args__ = (
        UniqueConstraint("token_digest", name="uq_user_sessions_token_digest"),
        Index("ix_user_sessions_user_id_expires_at", "user_id", "expires_at"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    user_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    token_digest: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"
    __table_args__ = (Index("ix_password_reset_tokens_user_expires", "user_id", "expires_at"),)

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, server_default=text("gen_random_uuid()"))
    user_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token_digest: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class UserState(Base):
    __tablename__ = "user_state"
    __table_args__ = (
        CheckConstraint("version >= 0", name="ck_user_state_version"),
    )

    user_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    style_profile: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, server_default=text("'{}'::jsonb"))
    preferences: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, server_default=text("'{}'::jsonb"))
    flags: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, server_default=text("'{}'::jsonb"))
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class Looks(Base):
    __tablename__ = "looks"
    __table_args__ = (
        CheckConstraint("char_length(title) BETWEEN 1 AND 200", name="ck_looks_title_len"),
    )

    code: Mapped[str] = mapped_column(Text, primary_key=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    image_ref: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    content_version: Mapped[str] = mapped_column(Text, nullable=False)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    deprecated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, server_default=text("'{}'::jsonb"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class RunTypes(Base):
    __tablename__ = "run_types"
    __table_args__ = (
        CheckConstraint("char_length(label) BETWEEN 1 AND 100", name="ck_run_types_label_len"),
        CheckConstraint("sort_order >= 0", name="ck_run_types_sort_order"),
    )

    code: Mapped[str] = mapped_column(Text, primary_key=True)
    label: Mapped[str] = mapped_column(Text, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class SignalTypes(Base):
    __tablename__ = "signal_types"
    __table_args__ = (
        CheckConstraint("char_length(label) BETWEEN 1 AND 100", name="ck_signal_types_label_len"),
        CheckConstraint("sort_order >= 0", name="ck_signal_types_sort_order"),
    )

    code: Mapped[str] = mapped_column(Text, primary_key=True)
    label: Mapped[str] = mapped_column(Text, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class AnalysisRuns(Base):
    __tablename__ = "analysis_runs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'completed', 'failed')",
            name="ck_analysis_runs_status",
        ),
        UniqueConstraint("user_id", "idempotency_key", name="uq_analysis_runs_idempotency"),
        UniqueConstraint("user_id", "id", name="uq_analysis_runs_owner_id"),
        Index("ix_analysis_runs_user_id_created_at", "user_id", "created_at"),
        Index(
            "ix_analysis_runs_user_id_run_type_created_at",
            "user_id",
            "run_type",
            "created_at",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    user_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    run_type: Mapped[str] = mapped_column(
        Text, ForeignKey("run_types.code", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'pending'"))
    engine_version: Mapped[str] = mapped_column(Text, nullable=False)
    # STEP 12.3 — combined knowledge provenance (`<catalog>+<OI>`, e.g.
    # "1.1+1.0"). Nullable: legacy rows predate the contract (NULL = unknown).
    # Independent from engine_version (rules-code revision).
    knowledge_version: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    input_media: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    result: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    error: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    idempotency_key: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


def _history_sql_values(values) -> str:
    return ", ".join(f"'{value}'" for value in values)


_HISTORY_EVIDENCE_FIELDS = AttributeHistoryEvidence.model_fields
_HISTORY_EVIDENCE_TYPES = {
    "confidence": "number",
    "confirmed_by_user": "boolean",
    "limitations": "array",
}
_HISTORY_EVIDENCE_CHECK = " AND ".join((
    "jsonb_typeof(evidence) = 'object'",
    f"evidence - ARRAY[{_history_sql_values(_HISTORY_EVIDENCE_FIELDS)}] = '{{}}'::jsonb",
    *(f"COALESCE(jsonb_typeof(evidence->'{key}'), 'null') IN "
      f"('null', '{_HISTORY_EVIDENCE_TYPES.get(key, 'string')}')"
      for key in _HISTORY_EVIDENCE_FIELDS),
    *(f"(evidence->>'{key}' IS NULL OR evidence->>'{key}' ~ "
      "'^[A-Za-z0-9][A-Za-z0-9_.:+-]{0,79}$')"
      for key in ("source", "model_version", "algorithm_version")),
    *(f"(evidence->>'{key}' IS NULL OR evidence->>'{key}' IN "
      f"({_history_sql_values(sorted(values))}))"
      for key, values in (("status", ATTRIBUTE_STATUSES), ("evidence_quality", EVIDENCE_QUALITIES))),
    *(f"(evidence->>'{key}' IS NULL OR (evidence->>'{key}' ~ "
      "'^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}([.][0-9]{1,6})?(Z|[+-][0-9]{2}:[0-9]{2})$' "
      f"AND pg_input_is_valid(evidence->>'{key}', 'timestamp with time zone')))"
      for key in ("observed_at", "analysis_timestamp", "confirmed_at")),
    "(evidence->>'confirmed_at' IS NULL OR evidence->'confirmed_by_user' IS NOT DISTINCT FROM 'true'::jsonb)",
    "COALESCE(jsonb_typeof(evidence->'limitations'), 'array') = 'array'",
    """(evidence->>'confidence' IS NULL OR
        (evidence->'confidence' >= '0'::jsonb AND evidence->'confidence' <= '1'::jsonb))""",
    f"""(evidence->>'limitations' IS NULL OR evidence->'limitations' <@
        to_jsonb(ARRAY[{_history_sql_values(EvidenceLimitation)}]))""",
))


class UserAttributeHistory(Base):
    """Staged scalar reconciliation records, owned by an account."""

    __tablename__ = "user_attribute_history"
    __table_args__ = (
        ForeignKeyConstraint(
            ("user_id", "source_run_id"), ("analysis_runs.user_id", "analysis_runs.id"),
            name="fk_user_attribute_history_owner_run", ondelete="SET NULL (source_run_id)",
        ),
        UniqueConstraint(
            "user_id", "operation_key", "event_ordinal", name="uq_user_attribute_history_operation",
        ),
        CheckConstraint(
            f"attribute_key IN ({_history_sql_values(STYLE_PROFILE_DB_KEYS)})",
            name="ck_user_attribute_history_attribute",
        ),
        CheckConstraint(
            f"event_kind IN ({_history_sql_values(AttributeEventKind)})",
            name="ck_user_attribute_history_kind",
        ),
        CheckConstraint(
            f"outcome IN ({_history_sql_values(AttributeOutcome)})",
            name="ck_user_attribute_history_outcome",
        ),
        CheckConstraint(
            f"reason_code IN ({_history_sql_values(AttributeReason)})",
            name="ck_user_attribute_history_reason",
        ),
        CheckConstraint("event_ordinal >= 0", name="ck_user_attribute_history_ordinal"),
        CheckConstraint(
            "profile_version_before >= 0 AND profile_version_after >= profile_version_before",
            name="ck_user_attribute_history_versions",
        ),
        CheckConstraint(
            """(event_kind = 'clear' AND candidate_value IS NULL AND (
                 outcome = 'rejected' OR (previous_value IS NOT NULL AND accepted_value IS NULL)
               )) OR (event_kind <> 'clear' AND (
                 outcome = 'rejected' OR (
                   candidate_value IS NOT NULL AND accepted_value IS NOT DISTINCT FROM candidate_value
                 )
               ))""",
            name="ck_user_attribute_history_event_values",
        ),
        CheckConstraint(
            """(outcome = 'rejected' AND accepted_value IS NOT DISTINCT FROM previous_value
                 AND profile_version_after = profile_version_before)
               OR (outcome = 'accepted' AND (
                 accepted_value IS NOT DISTINCT FROM previous_value
                 OR profile_version_after > profile_version_before
               ))""",
            name="ck_user_attribute_history_reconciliation",
        ),
        CheckConstraint(
            f"evidence IS NULL OR ({_HISTORY_EVIDENCE_CHECK})",
            name="ck_user_attribute_history_evidence",
        ),
        Index("ix_user_attribute_history_timeline", "user_id", "attribute_key", "recorded_at", "id"),
        Index(
            "ix_user_attribute_history_owner_run", "user_id", "source_run_id",
            postgresql_where=text("source_run_id IS NOT NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    user_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    attribute_key: Mapped[str] = mapped_column(Text, nullable=False)
    event_kind: Mapped[str] = mapped_column(Text, nullable=False)
    outcome: Mapped[str] = mapped_column(Text, nullable=False)
    reason_code: Mapped[str | None] = mapped_column(Text)
    previous_value: Mapped[str | None] = mapped_column(Text)
    candidate_value: Mapped[str | None] = mapped_column(Text)
    accepted_value: Mapped[str | None] = mapped_column(Text)
    evidence: Mapped[dict[str, Any] | None] = mapped_column(JSONB(none_as_null=True))
    source_run_id: Mapped[UUID | None] = mapped_column(Uuid)
    profile_version_before: Mapped[int] = mapped_column(Integer, nullable=False)
    profile_version_after: Mapped[int] = mapped_column(Integer, nullable=False)
    operation_key: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    event_ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class SavedLooks(Base):
    __tablename__ = "saved_looks"
    __table_args__ = (
        CheckConstraint("char_length(title) BETWEEN 1 AND 200", name="ck_saved_looks_title_len"),
        CheckConstraint(
            "source_context IN ('hairstyle', 'grooming', 'outfit', 'daily')",
            name="ck_saved_looks_source_context",
        ),
        UniqueConstraint("user_id", "idempotency_key", name="uq_saved_looks_idempotency"),
        Index("ix_saved_looks_user_id_created_at", "user_id", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    user_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    look_id: Mapped[Optional[str]] = mapped_column(
        Text, ForeignKey("looks.code", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(Text, nullable=False)
    # STEP 11.16 — backend-owned domain discriminator (hairstyle/grooming/
    # outfit, plus M9 "daily" via 0018). Nullable only for legacy rows
    # written before this contract (NULL = unknown); all new writes supply
    # a non-null value.
    source_context: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    idempotency_key: Mapped[str] = mapped_column(Text, nullable=False)
    source_run_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid, ForeignKey("analysis_runs.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class LearningSignals(Base):
    __tablename__ = "learning_signals"
    __table_args__ = (
        CheckConstraint("char_length(label) BETWEEN 1 AND 200", name="ck_learning_signals_label_len"),
        Index("ix_learning_signals_user_id_occurred_at", "user_id", "occurred_at"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    user_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    signal_type: Mapped[str] = mapped_column(
        Text, ForeignKey("signal_types.code", ondelete="RESTRICT"), nullable=False
    )
    label: Mapped[str] = mapped_column(Text, nullable=False)
    context: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class FeedbackEvents(Base):
    """One append-only user reaction (M11, UC-32, P1 feature-gated).

    Raw reaction history (rating / why + optional look/saved-look
    target) feeding the deferred derived-preference aggregation via
    reads — never state, never a learning signal. INSERT / SELECT
    only; no unique constraint beyond the PK (repeats with fresh keys
    append; idempotent replay is guarded by
    `uq_feedback_events_idempotency`). `rating` carries deliberately no
    CHECK (vocabulary pending the feedback design, BC-38/39, PR-12).
    Targets are SET NULL so feedback history survives target removal
    (BC-38/39, DEC-013).
    """

    __tablename__ = "feedback_events"
    __table_args__ = (
        UniqueConstraint("user_id", "idempotency_key", name="uq_feedback_events_idempotency"),
        Index("ix_feedback_events_user_id_occurred_at", "user_id", "occurred_at"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    user_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    target_look_id: Mapped[Optional[str]] = mapped_column(
        Text, ForeignKey("looks.code", ondelete="SET NULL"), nullable=True
    )
    target_saved_look_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid, ForeignKey("saved_looks.id", ondelete="SET NULL"), nullable=True
    )
    rating: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    idempotency_key: Mapped[str] = mapped_column(Text, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class ActivityDays(Base):
    """One styled-day row per user per day (E9, P1, M10-A).

    Streak history for `GET /v1/learning/summary` (endpoint #34, DEC-020
    §D): the current streak is recomputed from these rows at read time
    (PR-2); this table is the immutable per-day history. Rows are written
    only by the per-signal upsert riding the signal's own commit
    (`ActivityDayRepositorySQL.upsert_styled_day`); `summary` stays NULL
    in M10 v1 (no aggregate content defined).
    """

    __tablename__ = "activity_days"
    __table_args__ = (
        # BC-4: at most one row per user per day — the unique backing
        # btree doubles as the (user_id, day) streak-scan index (A8).
        UniqueConstraint("user_id", "day", name="uq_activity_days_user_day"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    user_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    day: Mapped[date] = mapped_column(Date, nullable=False)
    styled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    summary: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class StyleJourneyWeeklySnapshots(Base):
    """Immutable weekly Style Journey progress snapshot per user (SJ1).

    Records the user's authoritative style score and breakdown for a
    specific ISO week (`week_start` Monday .. `week_end` Sunday) in the
    user's timezone. Rows are insert-only (`ON CONFLICT DO NOTHING` on
    `(user_id, week_start)`) so historical weeks remain auditable and
    immutable.
    """

    __tablename__ = "style_journey_weekly_snapshots"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "week_start",
            name="uq_style_journey_weekly_snapshots_user_week",
        ),
        CheckConstraint(
            "week_end > week_start",
            name="ck_sj_weekly_snapshots_week_span",
        ),
        CheckConstraint(
            "style_score BETWEEN 60 AND 100",
            name="ck_sj_weekly_snapshots_style_score",
        ),
        CheckConstraint(
            "base_points = 60",
            name="ck_sj_weekly_snapshots_base_points",
        ),
        CheckConstraint(
            "wardrobe_points BETWEEN 0 AND 20",
            name="ck_sj_weekly_snapshots_wardrobe_points",
        ),
        CheckConstraint(
            "saved_points BETWEEN 0 AND 20",
            name="ck_sj_weekly_snapshots_saved_points",
        ),
        CheckConstraint(
            "styled_days_count BETWEEN 0 AND 7",
            name="ck_sj_weekly_snapshots_styled_days",
        ),
        CheckConstraint(
            "signals_count >= 0",
            name="ck_sj_weekly_snapshots_signals_count",
        ),
        Index(
            "ix_style_journey_weekly_snapshots_user_week",
            "user_id",
            "week_start",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    user_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    week_start: Mapped[date] = mapped_column(Date, nullable=False)
    week_end: Mapped[date] = mapped_column(Date, nullable=False)
    timezone: Mapped[str] = mapped_column(Text, nullable=False)
    style_score: Mapped[int] = mapped_column(Integer, nullable=False)
    base_points: Mapped[int] = mapped_column(Integer, nullable=False)
    wardrobe_points: Mapped[int] = mapped_column(Integer, nullable=False)
    saved_points: Mapped[int] = mapped_column(Integer, nullable=False)
    styled_days_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    signals_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    aggregation_policy: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'end_of_week_score_v1'")
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class WardrobeCategories(Base):
    __tablename__ = "wardrobe_categories"
    __table_args__ = (
        CheckConstraint("char_length(label) BETWEEN 1 AND 100", name="ck_wardrobe_categories_label_len"),
    )

    code: Mapped[str] = mapped_column(
        Text, primary_key=True, nullable=False
    )
    label: Mapped[str] = mapped_column(Text, nullable=False)
    sort_order: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class Colors(Base):
    __tablename__ = "colors"
    __table_args__ = (
        CheckConstraint("char_length(label) BETWEEN 1 AND 100", name="ck_colors_label_len"),
    )

    code: Mapped[str] = mapped_column(
        Text, primary_key=True, nullable=False
    )
    label: Mapped[str] = mapped_column(Text, nullable=False)
    sort_order: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class Materials(Base):
    __tablename__ = "materials"
    __table_args__ = (
        CheckConstraint("char_length(label) BETWEEN 1 AND 100", name="ck_materials_label_len"),
    )

    code: Mapped[str] = mapped_column(
        Text, primary_key=True, nullable=False
    )
    label: Mapped[str] = mapped_column(Text, nullable=False)
    sort_order: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class WardrobeItems(Base):
    __tablename__ = "wardrobe_items"

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid4, server_default=text("gen_random_uuid()")
    )
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    category_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("wardrobe_categories.code", ondelete="RESTRICT"),
        nullable=False,
    )
    color_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("colors.code", ondelete="RESTRICT"),
        nullable=False,
    )
    material_id: Mapped[Optional[str]] = mapped_column(
        Text,
        ForeignKey("materials.code", ondelete="RESTRICT"),
        nullable=True,
    )
    is_favorite: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    # STEP 2.9 (C-02-F Option B, owner-locked): vision-observed garment fit
    # (free-form observed string, NULL when absent) + its analyzer confidence
    # (0-1 float, NULL when unavailable). No CHECK: bounds live at the API
    # schema and the scoring gate; historical NULLs never fail.
    fit: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    fit_confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    image_ref: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONB, nullable=True
    )
    # WD-CLOSE-02A-R1 (DB-W02 / DB-W03): versioned attribute envelope with
    # provenance and overlapping classification membership. NULL means "no
    # information" - never confirmed absence. Shapes are validated by
    # app.domain.garment_attributes and the API schemas; the migration adds
    # only structural CHECKs.
    attributes: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONB(none_as_null=True), nullable=True
    )
    secondary_categories: Mapped[Optional[list[str]]] = mapped_column(
        JSONB(none_as_null=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class WardrobeWearEvents(Base):
    __tablename__ = "wardrobe_wear_events"
    __table_args__ = (
        # STEP 15.4 (migration 0013): scoped per row, not per group — one
        # logging action shares a key across its item rows.
        UniqueConstraint("user_id", "idempotency_key", "wardrobe_item_id", name="uq_wardrobe_wear_events_idempotency_item"),
        Index("ix_wardrobe_wear_events_user_id_wardrobe_item_id_worn_at", "user_id", "wardrobe_item_id", "worn_at"),
        Index("ix_wardrobe_wear_events_user_id_worn_at", "user_id", "worn_at"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    # STEP 15.3 — intentionally NO FK to wardrobe_items (No-FK-to-trigger
    # rule, RELATIONSHIP_CONSTRAINTS §3.4): wear rows are history and must
    # survive item deletion; stale UUIDs are ignored at read time.
    wardrobe_item_id: Mapped[UUID] = mapped_column(
        Uuid,
        nullable=False,
    )
    worn_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    # Correlates the rows of one logging action (single-item wear = a group
    # of one). Plain UUID, no parent table (STEP 15.2 granularity decision).
    wear_group_id: Mapped[UUID] = mapped_column(
        Uuid,
        nullable=False,
    )
    idempotency_key: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class WardrobeWearGroups(Base):
    __tablename__ = "wardrobe_wear_groups"
    __table_args__ = (
        UniqueConstraint("user_id", "idempotency_key", name="uq_wardrobe_wear_groups_idempotency"),
        Index("ix_wardrobe_wear_groups_user_saved_look_worn_at", "user_id", "saved_look_id", "worn_at"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    idempotency_key: Mapped[str] = mapped_column(Text, nullable=False)
    # STEP 15.4B — canonical request payload (sorted unique UUID strings)
    # for replay comparison ONLY; never a query axis (same rule as
    # `saved_looks.snapshot`). The row `id` IS the `wear_group_id` shared
    # by the action's `wardrobe_wear_events` rows.
    item_ids: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False
    )
    saved_look_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid,
        ForeignKey("saved_looks.id", ondelete="SET NULL", name="fk_wardrobe_wear_groups_saved_look"),
        nullable=True,
    )
    worn_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class EventType(Base):
    """M8 event-type vocabulary row (E3 `event_types`, P1, K9.1).

    System-owned controlled vocabulary (PR-3 deprecate-not-delete):
    exactly the 8 frozen M8 codes, seeded by migration 0017. Separate
    from the M5 knowledge occasions; `office` lives there, never here.
    """

    __tablename__ = "event_types"
    __table_args__ = (
        CheckConstraint("char_length(label) BETWEEN 1 AND 100", name="ck_event_types_label_len"),
    )

    code: Mapped[str] = mapped_column(
        Text, primary_key=True, nullable=False
    )
    label: Mapped[str] = mapped_column(Text, nullable=False)
    sort_order: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class UserEvent(Base):
    """A user-created calendar event (E3 `user_events`, P1, M8-A).

    Current state (dated, editable): full-replace PUT, physical DELETE
    (no archive column). `event_date` is a `DATE` value object, never a
    timestamp; `event_time` is optional wall-clock `TIME` only — never
    converted, never timezone-aware (DEC-016). Duplicates allowed (no
    unique constraint beyond the PK, F-8). Feeds `preferred_occasions`
    (R36) and seeds outfit generation (R35) at the use-case layer —
    never from this model.
    """

    __tablename__ = "user_events"
    __table_args__ = (
        CheckConstraint("char_length(title) BETWEEN 1 AND 200", name="ck_user_events_title_len"),
        CheckConstraint(
            "location IS NULL OR char_length(location) BETWEEN 1 AND 200",
            name="ck_user_events_location_len",
        ),
        CheckConstraint(
            "notes IS NULL OR char_length(notes) BETWEEN 1 AND 2000",
            name="ck_user_events_notes_len",
        ),
        Index("ix_user_events_user_id_event_date", "user_id", "event_date"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(Text, nullable=False)
    event_type_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("event_types.code", ondelete="RESTRICT"),
        nullable=False,
    )
    event_date: Mapped[date] = mapped_column(Date, nullable=False)
    event_time: Mapped[Optional[time]] = mapped_column(Time, nullable=True)
    location: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class CollectionRun(Base):
    """One ingestion attempt against one authorized source (D2).

    Operational audit row: the counters record what the adapter batch did
    (fetched/inserted/updated/skipped/failed) and `error_summary` carries a
    sanitized failure note only — never credentials or raw payloads.
    `status` is running -> completed|failed; `finished_at` is stamped on
    completion. INSERT / update-on-finish only.
    """

    __tablename__ = "collection_runs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('running', 'completed', 'failed')",
            name="ck_collection_runs_status",
        ),
        CheckConstraint(
            "fetched_count >= 0 AND inserted_count >= 0 AND updated_count >= 0 "
            "AND skipped_count >= 0 AND failed_count >= 0",
            name="ck_collection_runs_counts_nonnegative",
        ),
        CheckConstraint(
            "finished_at IS NULL OR finished_at >= started_at",
            name="ck_collection_runs_finished_after_start",
        ),
        CheckConstraint(
            "error_summary IS NULL OR char_length(error_summary) <= 2000",
            name="ck_collection_runs_error_summary_len",
        ),
        Index("ix_collection_runs_source_started_at", "source", "started_at"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    source: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'running'")
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    finished_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    fetched_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    inserted_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    updated_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    skipped_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    failed_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    error_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class RawSourceRecord(Base):
    """The verbatim provider payload for one source record (D2).

    Provenance is immutable: `payload` is the original structured provider
    payload and `payload_hash` is its deterministic digest. Normalized
    values are written to ``products`` — they never overwrite this row.
    ``(source, payload_hash)`` is unique so re-fetching an identical
    payload never duplicates storage. ``collection_run_id`` is CASCADE:
    a raw record has no meaning without its run. `error` text is sanitized
    and bounded. No image binaries are ever stored.
    """

    __tablename__ = "raw_source_records"
    __table_args__ = (
        CheckConstraint(
            "processing_status IN ('pending', 'processed', 'failed', 'skipped')",
            name="ck_raw_source_records_status",
        ),
        CheckConstraint(
            "char_length(payload_hash) BETWEEN 1 AND 128",
            name="ck_raw_source_records_payload_hash_len",
        ),
        CheckConstraint(
            "processing_error IS NULL OR char_length(processing_error) <= 2000",
            name="ck_raw_source_records_processing_error_len",
        ),
        UniqueConstraint(
            "source",
            "payload_hash",
            name="uq_raw_source_records_source_payload_hash",
        ),
        Index(
            "ix_raw_source_records_source_record_id",
            "source",
            "source_record_id",
        ),
        Index("ix_raw_source_records_processing_status", "processing_status"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    collection_run_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("collection_runs.id", ondelete="CASCADE"), nullable=False
    )
    source: Mapped[str] = mapped_column(Text, nullable=False)
    source_record_id: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    payload_hash: Mapped[str] = mapped_column(Text, nullable=False)
    source_timestamp: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    processing_status: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'pending'")
    )
    processing_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class Product(Base):
    """One canonical, normalized product (D2).

    Normalized values only; the source payload and historical raw rows stay
    in ``raw_source_records``. ``image_urls`` holds provider CDN URLs (never
    binaries). Price is exact ``NUMERIC(12,2)`` (None = unprovided, never
    fabricated). ``first_seen_at``/``last_verified_at`` split discovery from
    verification time.
    """

    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("char_length(title) BETWEEN 1 AND 300", name="ck_products_title_len"),
        CheckConstraint(
            "brand IS NULL OR char_length(brand) BETWEEN 1 AND 150",
            name="ck_products_brand_len",
        ),
        CheckConstraint(
            "category IS NULL OR char_length(category) BETWEEN 1 AND 100",
            name="ck_products_category_len",
        ),
        CheckConstraint(
            "subcategory IS NULL OR char_length(subcategory) BETWEEN 1 AND 100",
            name="ck_products_subcategory_len",
        ),
        CheckConstraint("price IS NULL OR price >= 0", name="ck_products_price_nonnegative"),
        CheckConstraint(
            "currency IS NULL OR char_length(currency) BETWEEN 1 AND 10",
            name="ck_products_currency_len",
        ),
        Index("ix_products_category", "category"),
        Index("ix_products_brand", "brand"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    title: Mapped[str] = mapped_column(Text, nullable=False)
    brand: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    category: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    subcategory: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    attributes: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    price: Mapped[Optional[float]] = mapped_column(Numeric(12, 2), nullable=True)
    currency: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    availability: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    product_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    image_urls: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    last_verified_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class ProductSourceMap(Base):
    """One source identity mapped to one canonical product (D2).

    ``(source, source_product_id)`` is unique, so a given source product
    always resolves to exactly one canonical product while many source rows
    may point at the same product. ``raw_source_record_id`` preserves the
    lineage back to the verbatim payload (SET NULL keeps the mapping if a
    historical raw record is removed).
    """

    __tablename__ = "product_source_map"
    __table_args__ = (
        CheckConstraint(
            "char_length(source_product_id) BETWEEN 1 AND 200",
            name="ck_product_source_map_source_product_id_len",
        ),
        UniqueConstraint(
            "source",
            "source_product_id",
            name="uq_product_source_map_source_product",
        ),
        Index("ix_product_source_map_product_id", "product_id"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    product_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    source: Mapped[str] = mapped_column(Text, nullable=False)
    source_product_id: Mapped[str] = mapped_column(Text, nullable=False)
    raw_source_record_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid, ForeignKey("raw_source_records.id", ondelete="SET NULL"), nullable=True
    )
    observed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class ProductObservation(Base):
    """One append-only observation of a source listing (D5).

    Every successfully normalized listing is recorded once, capturing the
    metrics the pipeline actually has (price/currency/availability — NULL when
    unprovided, never zero). ``observed_at`` is collection time;
    ``source_timestamp`` is the source's own publication/update time (NULL if
    not supplied). ``raw_source_record_id`` is unique so re-processing a raw
    record cannot duplicate its observation; repeated identical collection
    runs are already deduped at the raw layer and therefore add no false
    trend evidence. Provenance (``collection_run_id`` +
    ``raw_source_record_id``) uses SET NULL so history outlives operational
    cleanup. No cleanup/deletion is implemented here.
    """

    __tablename__ = "product_observations"
    __table_args__ = (
        CheckConstraint(
            "char_length(source_product_id) BETWEEN 1 AND 200",
            name="ck_product_observations_source_product_id_len",
        ),
        CheckConstraint(
            "char_length(payload_hash) BETWEEN 1 AND 128",
            name="ck_product_observations_payload_hash_len",
        ),
        CheckConstraint(
            "price IS NULL OR price >= 0",
            name="ck_product_observations_price_nonnegative",
        ),
        CheckConstraint(
            "currency IS NULL OR char_length(currency) BETWEEN 1 AND 10",
            name="ck_product_observations_currency_len",
        ),
        Index(
            "uq_product_observations_raw_source_record",
            "raw_source_record_id",
            unique=True,
        ),
        Index(
            "ix_product_observations_product_observed_at",
            "product_id",
            "observed_at",
        ),
        Index(
            "ix_product_observations_source_observed_at",
            "source",
            "observed_at",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    product_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    source: Mapped[str] = mapped_column(Text, nullable=False)
    source_product_id: Mapped[str] = mapped_column(Text, nullable=False)
    collection_run_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid, ForeignKey("collection_runs.id", ondelete="SET NULL"), nullable=True
    )
    raw_source_record_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid, ForeignKey("raw_source_records.id", ondelete="SET NULL"), nullable=True
    )
    payload_hash: Mapped[str] = mapped_column(Text, nullable=False)
    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    source_timestamp: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    price: Mapped[Optional[float]] = mapped_column(Numeric(12, 2), nullable=True)
    currency: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    availability: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class SearchInterestObservation(Base):
    """One append-only concept-level search-interest observation (D9B).

    A **relative** search-interest signal for a query/topic in a geography and
    an aggregation period — not a product listing. Kept in its own table so it
    can never be confused with ``products``/``product_observations``: there is
    no product id and no price/availability here.

    Semantics:
    - ``value`` is present only when ``value_status='present'``; missing /
      suppressed / invalid stay NULL (never 0).
    - ``period_start``/``period_end`` bound the observation period (aware UTC);
      ``source_timestamp`` is provider time and ``observed_at`` is collection
      time — distinct, and NULL when the provider supplies none.
    - ``raw_source_record_id`` is unique, and ``(source, metric, query_kind,
      query_key, geo_scope, aggregation_interval, period_start, period_end)`` is
      unique, so repeated collection never duplicates or inflates a series.
    - ``synthetic`` marks fixture/test evidence — never real provider data.
    """

    __tablename__ = "search_interest_observations"
    __table_args__ = (
        CheckConstraint(
            "metric = 'search_interest'",
            name="ck_search_interest_observations_metric",
        ),
        CheckConstraint(
            "query_kind IN ('search_term', 'topic')",
            name="ck_search_interest_observations_query_kind",
        ),
        CheckConstraint(
            "geo_scope_type IN ('country', 'region', 'worldwide')",
            name="ck_search_interest_observations_geo_type",
        ),
        CheckConstraint(
            "aggregation_interval IN ('daily', 'weekly', 'monthly', 'yearly')",
            name="ck_search_interest_observations_interval",
        ),
        CheckConstraint(
            "value_status IN ('present', 'missing', 'suppressed', 'invalid')",
            name="ck_search_interest_observations_value_status",
        ),
        CheckConstraint(
            "(value_status = 'present' AND value IS NOT NULL) "
            "OR (value_status <> 'present' AND value IS NULL)",
            name="ck_search_interest_observations_value_consistency",
        ),
        CheckConstraint(
            "period_end > period_start",
            name="ck_search_interest_observations_period_order",
        ),
        CheckConstraint(
            "is_relative",
            name="ck_search_interest_observations_is_relative",
        ),
        CheckConstraint(
            "char_length(query_key) BETWEEN 1 AND 200",
            name="ck_search_interest_observations_query_key_len",
        ),
        CheckConstraint(
            "char_length(query_display) BETWEEN 1 AND 300",
            name="ck_search_interest_observations_query_display_len",
        ),
        CheckConstraint(
            "char_length(value_scale) BETWEEN 1 AND 120",
            name="ck_search_interest_observations_value_scale_len",
        ),
        CheckConstraint(
            "char_length(payload_hash) BETWEEN 1 AND 128",
            name="ck_search_interest_observations_payload_hash_len",
        ),
        UniqueConstraint(
            "source",
            "metric",
            "query_kind",
            "query_key",
            "geo_scope",
            "aggregation_interval",
            "period_start",
            "period_end",
            name="uq_search_interest_observations_natural_key",
        ),
        Index(
            "uq_search_interest_observations_raw_source_record",
            "raw_source_record_id",
            unique=True,
        ),
        Index(
            "ix_search_interest_observations_query_geo_period",
            "query_key",
            "geo_scope",
            "period_start",
        ),
        Index(
            "ix_search_interest_observations_source_observed_at",
            "source",
            "observed_at",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    collection_run_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid, ForeignKey("collection_runs.id", ondelete="SET NULL"), nullable=True
    )
    raw_source_record_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid, ForeignKey("raw_source_records.id", ondelete="SET NULL"), nullable=True
    )
    source: Mapped[str] = mapped_column(Text, nullable=False)
    metric: Mapped[str] = mapped_column(Text, nullable=False)
    query_kind: Mapped[str] = mapped_column(Text, nullable=False)
    query_key: Mapped[str] = mapped_column(Text, nullable=False)
    query_display: Mapped[str] = mapped_column(Text, nullable=False)
    geo_scope: Mapped[str] = mapped_column(Text, nullable=False)
    geo_scope_type: Mapped[str] = mapped_column(Text, nullable=False)
    aggregation_interval: Mapped[str] = mapped_column(Text, nullable=False)
    period_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    period_end: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    value: Mapped[Optional[float]] = mapped_column(Numeric(18, 6), nullable=True)
    value_scale: Mapped[str] = mapped_column(Text, nullable=False)
    value_status: Mapped[str] = mapped_column(Text, nullable=False)
    is_relative: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    source_timestamp: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    query_config_version: Mapped[str] = mapped_column(Text, nullable=False)
    synthetic: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    payload_hash: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class MediaAttentionObservation(Base):
    """One append-only concept-level media-attention observation (D9B).

    Represents an aggregated editorial press signal over a geography and period,
    derived from clustered, deduplicated media articles. Kept in its own table so
    it can never be confused with ``products``/``product_observations`` or
    ``search_interest_observations``.

    Semantics:
    - ``value`` represents the estimated deduplicated story count and is present
      only when ``value_status = 'present'`` and ``completeness_status = 'complete'``.
      Missing, suppressed, or invalid stay NULL (never 0).
    - Status matrix is strictly closed: exactly 4 valid pairs:
      ('present', 'complete'), ('suppressed', 'truncated'),
      ('missing', 'unavailable'), ('invalid', 'unavailable').
    - Count hierarchy:
      - empirical zero: raw_article_count = 0 => outlets = 0, stories = 0, value = 0.0.
      - positive branch: raw_article_count >= 1 => 1 <= outlets <= raw, 1 <= stories <= raw, value == float(stories) >= 1.0.
    - PostgreSQL numeric checks: value <> NaN, value <> Infinity, value <> -Infinity.
    - ``period_start``/``period_end`` bound the observation period (aware UTC).
    - Natural key includes ``query_config_version`` and ``clustering_version``
      to guarantee coexistence of different configurations and clustering algorithms
      without overwriting historical observations.
    - Idempotent repeated collection preserves the original observation.
    """

    __tablename__ = "media_attention_observations"
    __table_args__ = (
        CheckConstraint(
            "metric = 'media_attention'",
            name="ck_media_attention_observations_metric",
        ),
        CheckConstraint(
            "query_kind IN ('concept', 'search_term', 'topic')",
            name="ck_media_attention_observations_query_kind",
        ),
        CheckConstraint(
            "geo_scope_type IN ('country', 'region', 'worldwide')",
            name="ck_media_attention_observations_geo_type",
        ),
        CheckConstraint(
            "aggregation_interval IN ('daily', 'weekly', 'monthly', 'rolling_7d')",
            name="ck_media_attention_observations_interval",
        ),
        CheckConstraint(
            "value_status IS NOT NULL AND completeness_status IS NOT NULL AND ("
            "  (value_status = 'present' AND completeness_status = 'complete') OR "
            "  (value_status = 'suppressed' AND completeness_status = 'truncated') OR "
            "  (value_status = 'missing' AND completeness_status = 'unavailable') OR "
            "  (value_status = 'invalid' AND completeness_status = 'unavailable')"
            ")",
            name="ck_media_attention_observations_status_matrix",
        ),
        CheckConstraint(
            "CASE "
            "  WHEN value_status = 'present' THEN ("
            "    value IS NOT NULL "
            "    AND value <> 'NaN'::numeric "
            "    AND value <> 'Infinity'::numeric "
            "    AND value <> '-Infinity'::numeric "
            "    AND raw_article_count IS NOT NULL "
            "    AND distinct_outlet_count IS NOT NULL "
            "    AND estimated_deduplicated_story_count IS NOT NULL "
            "    AND value = estimated_deduplicated_story_count "
            "    AND ("
            "      (raw_article_count = 0 "
            "       AND distinct_outlet_count = 0 "
            "       AND estimated_deduplicated_story_count = 0 "
            "       AND value = 0.0) "
            "      OR "
            "      (raw_article_count >= 1 "
            "       AND distinct_outlet_count >= 1 "
            "       AND distinct_outlet_count <= raw_article_count "
            "       AND estimated_deduplicated_story_count >= 1 "
            "       AND estimated_deduplicated_story_count <= raw_article_count "
            "       AND value >= 1.0) "
            "    )"
            "  ) "
            "  WHEN value_status IN ('suppressed', 'missing', 'invalid') THEN ("
            "    value IS NULL "
            "    AND raw_article_count IS NULL "
            "    AND distinct_outlet_count IS NULL "
            "    AND estimated_deduplicated_story_count IS NULL"
            "  ) "
            "  ELSE FALSE "
            "END",
            name="ck_media_attention_observations_value_counts_integrity",
        ),
        CheckConstraint(
            "period_end > period_start",
            name="ck_media_attention_observations_period_order",
        ),
        CheckConstraint(
            "char_length(query_key) BETWEEN 1 AND 200",
            name="ck_media_attention_observations_query_key_len",
        ),
        CheckConstraint(
            "char_length(query_display) BETWEEN 1 AND 300",
            name="ck_media_attention_observations_query_display_len",
        ),
        CheckConstraint(
            "char_length(value_scale) BETWEEN 1 AND 120",
            name="ck_media_attention_observations_value_scale_len",
        ),
        CheckConstraint(
            "char_length(query_config_version) BETWEEN 1 AND 60",
            name="ck_media_attention_observations_query_config_ver_len",
        ),
        CheckConstraint(
            "char_length(clustering_version) BETWEEN 1 AND 60",
            name="ck_media_attention_observations_clustering_ver_len",
        ),
        UniqueConstraint(
            "source",
            "metric",
            "query_kind",
            "query_key",
            "geo_scope",
            "aggregation_interval",
            "period_start",
            "period_end",
            "query_config_version",
            "clustering_version",
            name="uq_media_attention_observations_natural_key",
        ),
        Index(
            "ix_media_attention_observations_query_geo_period",
            "query_key",
            "geo_scope",
            "period_start",
        ),
        Index(
            "ix_media_attention_observations_source_observed_at",
            "source",
            "observed_at",
        ),
        Index(
            "ix_media_attention_observations_run_id",
            "collection_run_id",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    collection_run_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid, ForeignKey("collection_runs.id", ondelete="SET NULL"), nullable=True
    )
    source: Mapped[str] = mapped_column(Text, nullable=False)
    metric: Mapped[str] = mapped_column(Text, nullable=False)
    query_kind: Mapped[str] = mapped_column(Text, nullable=False)
    query_key: Mapped[str] = mapped_column(Text, nullable=False)
    query_display: Mapped[str] = mapped_column(Text, nullable=False)
    geo_scope: Mapped[str] = mapped_column(Text, nullable=False)
    geo_scope_type: Mapped[str] = mapped_column(Text, nullable=False)
    aggregation_interval: Mapped[str] = mapped_column(Text, nullable=False)
    period_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    period_end: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    value: Mapped[Optional[float]] = mapped_column(Numeric(18, 6), nullable=True)
    value_scale: Mapped[str] = mapped_column(Text, nullable=False)
    value_status: Mapped[str] = mapped_column(Text, nullable=False)
    completeness_status: Mapped[str] = mapped_column(Text, nullable=False)
    raw_article_count: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True
    )
    distinct_outlet_count: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True
    )
    estimated_deduplicated_story_count: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True
    )
    query_config_version: Mapped[str] = mapped_column(Text, nullable=False)
    clustering_version: Mapped[str] = mapped_column(Text, nullable=False)
    contributing_raw_record_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    provenance_pruned: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    is_relative: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    source_timestamp: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    synthetic: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class MediaAttentionContributingRecord(Base):
    """Linkage between a media-attention observation and a raw source record (D9B).

    Provides durable, bidirectionally indexable provenance from an aggregated story
    observation back to each contributing raw article payload.
    - Foreign key to ``media_attention_observations.id`` uses ON DELETE CASCADE.
    - Foreign key to ``raw_source_records.id`` uses ON DELETE CASCADE.
    - Deleting raw records during retention pruning (e.g. 180-day hot storage cleanup)
      safely cascades and removes the join row, leaving the parent observation intact.
    """

    __tablename__ = "media_attention_contributing_records"
    __table_args__ = (
        UniqueConstraint(
            "observation_id",
            "raw_source_record_id",
            name="uq_media_attention_contrib_obs_raw",
        ),
        Index(
            "ix_media_attention_contrib_raw_id",
            "raw_source_record_id",
        ),
        Index(
            "ix_media_attention_contrib_cluster_id",
            "similarity_cluster_id",
        ),
        CheckConstraint(
            "char_length(outlet_domain) BETWEEN 1 AND 255",
            name="ck_media_attention_contrib_outlet_domain_len",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    observation_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("media_attention_observations.id", ondelete="CASCADE"),
        nullable=False,
    )
    raw_source_record_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("raw_source_records.id", ondelete="CASCADE"),
        nullable=False,
    )
    similarity_cluster_id: Mapped[UUID] = mapped_column(
        Uuid, nullable=False
    )
    is_canonical: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    outlet_domain: Mapped[str] = mapped_column(
        Text, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class DiscoveryEvent(Base):
    """Discovery interaction events ledger for telemetry and behavioral analytics (DISCOVERY-10A)."""

    __tablename__ = "discovery_events"
    __table_args__ = (
        CheckConstraint(
            "(user_id IS NOT NULL AND guest_session_id IS NULL) OR "
            "(user_id IS NULL AND guest_session_id IS NOT NULL)",
            name="ck_discovery_events_identity",
        ),
        CheckConstraint(
            "event_type IN ('product_impression', 'product_click', 'product_save', 'product_unsave', 'look_select', 'offer_click')",
            name="ck_discovery_events_event_type",
        ),
        CheckConstraint(
            "target_type IN ('product', 'complete_look')",
            name="ck_discovery_events_target_type",
        ),
        CheckConstraint(
            "(target_type = 'complete_look' AND product_id IS NULL) OR (target_type = 'product')",
            name="ck_discovery_events_target_consistency",
        ),
        CheckConstraint(
            "surface IN ('for_you_hero', 'for_you_grid', 'because_you_like', 'complete_looks', 'product_offers', 'product_offer_sheet')",
            name="ck_discovery_events_surface",
        ),
        CheckConstraint(
            "position IS NULL OR (position >= 0 AND position <= 1000)",
            name="ck_discovery_events_position",
        ),
        Index(
            "uq_discovery_events_user_event",
            "user_id",
            "client_event_id",
            unique=True,
            postgresql_where=text("user_id IS NOT NULL"),
        ),
        Index(
            "uq_discovery_events_guest_event",
            "guest_session_id",
            "client_event_id",
            unique=True,
            postgresql_where=text("guest_session_id IS NOT NULL"),
        ),
        Index(
            "ix_discovery_events_user_type_received",
            "user_id",
            "event_type",
            text("received_at DESC"),
            postgresql_where=text("user_id IS NOT NULL"),
        ),
        Index(
            "ix_discovery_events_product_type_received",
            "product_id",
            "event_type",
            text("received_at DESC"),
            postgresql_where=text("product_id IS NOT NULL"),
        ),
        Index(
            "ix_discovery_events_received_at",
            "received_at",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    user_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    guest_session_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid, nullable=True
    )
    event_type: Mapped[str] = mapped_column(Text, nullable=False)
    target_type: Mapped[str] = mapped_column(Text, nullable=False)
    target_id: Mapped[str] = mapped_column(Text, nullable=False)
    product_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid, ForeignKey("products.id", ondelete="SET NULL"), nullable=True
    )
    surface: Mapped[str] = mapped_column(Text, nullable=False)
    position: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    client_event_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    payload_hash: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    client_occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("clock_timestamp()")
    )


class Retailer(Base):
    """Verified retailer/merchant registry for multi-retailer offers (DISCOVERY-10B-2)."""

    __tablename__ = "retailers"
    __table_args__ = (
        UniqueConstraint("slug", name="uq_retailers_slug"),
        CheckConstraint(
            "char_length(slug) BETWEEN 1 AND 100",
            name="ck_retailers_slug_len",
        ),
        CheckConstraint(
            "char_length(name) BETWEEN 1 AND 200",
            name="ck_retailers_name_len",
        ),
        CheckConstraint(
            "char_length(domain) BETWEEN 1 AND 200",
            name="ck_retailers_domain_len",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    slug: Mapped[str] = mapped_column(Text, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    domain: Mapped[str] = mapped_column(Text, nullable=False)
    affiliate_network: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    affiliate_url_template: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class ProductVariant(Base):
    """Product variant (size/color/SKU) under a canonical product (DISCOVERY-10B-2)."""

    __tablename__ = "product_variants"
    __table_args__ = (
        CheckConstraint(
            "sku IS NULL OR char_length(sku) BETWEEN 1 AND 100",
            name="ck_product_variants_sku_len",
        ),
        CheckConstraint(
            "gtin IS NULL OR char_length(gtin) BETWEEN 8 AND 14",
            name="ck_product_variants_gtin_len",
        ),
        CheckConstraint(
            "size IS NULL OR char_length(size) BETWEEN 1 AND 50",
            name="ck_product_variants_size_len",
        ),
        CheckConstraint(
            "color IS NULL OR char_length(color) BETWEEN 1 AND 50",
            name="ck_product_variants_color_len",
        ),
        Index("ix_product_variants_product_id", "product_id"),
        Index(
            "ix_product_variants_gtin",
            "gtin",
            postgresql_where=text("gtin IS NOT NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    product_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    sku: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    gtin: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    size: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    color: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    attributes: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class RetailerOffer(Base):
    """Independent retailer-specific commercial product offer (DISCOVERY-10B-2)."""

    __tablename__ = "retailer_offers"
    __table_args__ = (
        UniqueConstraint(
            "retailer_id",
            "source_product_id",
            name="uq_retailer_offers_retailer_source_product",
        ),
        CheckConstraint(
            "price >= 0",
            name="ck_retailer_offers_price_nonnegative",
        ),
        CheckConstraint(
            "original_price IS NULL OR original_price >= 0",
            name="ck_retailer_offers_original_price_nonnegative",
        ),
        CheckConstraint(
            "char_length(currency) BETWEEN 1 AND 10",
            name="ck_retailer_offers_currency_len",
        ),
        CheckConstraint(
            "char_length(source_product_id) BETWEEN 1 AND 200",
            name="ck_retailer_offers_source_product_id_len",
        ),
        CheckConstraint(
            "product_url IS NULL OR char_length(product_url) BETWEEN 1 AND 2048",
            name="ck_retailer_offers_product_url_len",
        ),
        Index("ix_retailer_offers_product_id", "product_id"),
        Index("ix_retailer_offers_retailer_id", "retailer_id"),
        Index("ix_retailer_offers_last_checked_at", "last_checked_at"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    product_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    retailer_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("retailers.id", ondelete="CASCADE"), nullable=False
    )
    variant_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid, ForeignKey("product_variants.id", ondelete="SET NULL"), nullable=True
    )
    source_product_id: Mapped[str] = mapped_column(Text, nullable=False)
    raw_source_record_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid, ForeignKey("raw_source_records.id", ondelete="SET NULL"), nullable=True
    )
    product_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    affiliate_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    price: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    original_price: Mapped[Optional[float]] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    currency: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'INR'")
    )
    availability: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    in_stock: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    last_checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class OfferPriceHistory(Base):
    """Append-only price history and freshness audit ledger for offers (DISCOVERY-10B-2)."""

    __tablename__ = "offer_price_history"
    __table_args__ = (
        CheckConstraint(
            "price >= 0",
            name="ck_offer_price_history_price_nonnegative",
        ),
        CheckConstraint(
            "char_length(currency) BETWEEN 1 AND 10",
            name="ck_offer_price_history_currency_len",
        ),
        Index(
            "ix_offer_price_history_offer_observed",
            "offer_id",
            text("observed_at DESC"),
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    offer_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("retailer_offers.id", ondelete="CASCADE"), nullable=False
    )
    price: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'INR'")
    )
    availability: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    source_timestamp: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    raw_source_record_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid, ForeignKey("raw_source_records.id", ondelete="SET NULL"), nullable=True
    )


class MediaUploadAuthorization(Base):
    """Durable media upload authorization ledger (Stage 2 P0-4 / M16, Migration 0033)."""

    __tablename__ = "media_upload_authorizations"
    __table_args__ = (
        UniqueConstraint("upload_id", name="uq_media_upload_authorizations_upload_id"),
        Index(
            "ix_media_upload_authorizations_user_rate",
            "user_id",
            "created_at",
        ),
        Index("ix_media_upload_authorizations_expires_at", "expires_at"),
        Index("ix_media_upload_authorizations_status", "status"),
        Index(
            "ix_media_upload_authorizations_lease",
            "status",
            "processing_lease_expires_at",
        ),
    )

    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE", name="fk_media_upload_authorizations_user_id"),
        primary_key=True,
        nullable=False,
    )
    idempotency_key: Mapped[str] = mapped_column(
        Text, primary_key=True, nullable=False
    )
    upload_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    key_version: Mapped[str] = mapped_column(Text, nullable=False)
    request_fingerprint: Mapped[str] = mapped_column(Text, nullable=False)
    staging_key: Mapped[str] = mapped_column(Text, nullable=False)
    content_type: Mapped[str] = mapped_column(Text, nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    # Stage 2 P0-4 Phase 3: Media upload completion lifecycle and canonical metadata
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default="authorized"
    )
    canonical_key: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    canonical_sha256: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    canonical_size_bytes: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    canonical_width: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    canonical_height: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    failure_reason: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    processing_attempts: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="0"
    )

    # Stage 2 P0-4 Phase 3.1 & 3.2: Durable processing lease and fencing token coordination
    processing_started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    processing_lease_expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    processing_lease_token: Mapped[Optional[UUID]] = mapped_column(
        Uuid, nullable=True
    )


class TryOnJobModel(Base):
    """Durable Virtual Try-On jobs ledger (Phase 5C, Migration 0037)."""

    __tablename__ = "tryon_jobs"
    __table_args__ = (
        Index("ix_tryon_jobs_user_created", "user_id", "created_at"),
        Index("ix_tryon_jobs_status", "status"),
        Index("ix_tryon_jobs_status_lease_expires", "status", "lease_expires_at"),
        UniqueConstraint("user_id", "idempotency_key", name="uq_tryon_jobs_user_idempotency"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid4, server_default=text("gen_random_uuid()")
    )
    user_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE", name="fk_tryon_jobs_user_id"),
        nullable=False,
    )
    outfit_source: Mapped[str] = mapped_column(
        Text, nullable=False, server_default="wardrobe"
    )
    garment_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid,
        ForeignKey("wardrobe_items.id", ondelete="SET NULL", name="fk_tryon_jobs_garment_id"),
        nullable=True,
    )
    garment_ids: Mapped[Optional[list[Any]]] = mapped_column(
        JSONB, nullable=True
    )
    provider: Mapped[str] = mapped_column(
        String(64), nullable=False, server_default="mock"
    )
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default="queued"
    )
    person_media_ref: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONB, nullable=True
    )
    result_media_ref: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONB, nullable=True
    )
    consent_version: Mapped[str] = mapped_column(
        String(64), nullable=False
    )
    consent_accepted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    idempotency_key: Mapped[Optional[str]] = mapped_column(
        String(128), nullable=True
    )
    request_fingerprint: Mapped[Optional[str]] = mapped_column(
        String(64), nullable=True
    )
    error_code: Mapped[Optional[str]] = mapped_column(
        String(64), nullable=True
    )
    error_message: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True
    )
    retry_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="0"
    )
    retry_of_job_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid,
        ForeignKey("tryon_jobs.id", ondelete="SET NULL", name="fk_tryon_jobs_retry_of_job_id"),
        nullable=True,
    )
    processing_started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    worker_id: Mapped[Optional[str]] = mapped_column(
        String(128), nullable=True
    )
    lease_token: Mapped[Optional[UUID]] = mapped_column(
        Uuid, nullable=True
    )
    lease_expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class StyleChallenge(Base):
    """Customer-controlled style challenge instance (H05.5-D)."""

    __tablename__ = "style_challenges"
    __table_args__ = (
        CheckConstraint(
            "status IN ('suggested', 'active', 'paused', 'completed', 'withdrawn')",
            name="ck_style_challenges_status",
        ),
        CheckConstraint("challenge_revision >= 1", name="ck_style_challenges_revision"),
        CheckConstraint("progress_completed >= 0", name="ck_style_challenges_prog_done"),
        CheckConstraint(
            "progress_total >= progress_completed",
            name="ck_style_challenges_prog_total",
        ),
        CheckConstraint("version >= 1", name="ck_style_challenges_version"),
        CheckConstraint(
            "status = 'suggested' OR status = 'withdrawn' OR explicitly_accepted = true",
            name="ck_style_challenges_explicit_accept",
        ),
        UniqueConstraint("id", "user_id", name="uq_style_challenges_id_user"),
        Index("ix_style_challenges_user_status", "user_id", "status", "created_at"),
        Index(
            "uq_style_challenges_user_idempotency",
            "user_id",
            "idempotency_key",
            unique=True,
            postgresql_where=text("idempotency_key IS NOT NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, server_default=text("gen_random_uuid()"))
    user_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    challenge_key: Mapped[str] = mapped_column(Text, nullable=False)
    challenge_revision: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("1"))
    title: Mapped[str] = mapped_column(Text, nullable=False)
    domain: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'active'"))
    explicitly_accepted: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    goal_id: Mapped[Optional[UUID]] = mapped_column(Uuid, nullable=True)
    linked_resource_id: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    linked_resource_type: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    linked_resource_revision: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    activities_state: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    progress_completed: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    progress_total: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    customer_confirmation_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    accepted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    paused_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    withdrawn_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("1"))
    idempotency_key: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )



class StyleRealWorldAction(Base):
    """Customer-reported real-world appearance action (H05.5-D)."""

    __tablename__ = "style_real_world_actions"
    __table_args__ = (
        CheckConstraint("char_length(btrim(title)) BETWEEN 1 AND 200", name="ck_style_actions_title_len"),
        CheckConstraint(
            "action_type IN ('received_haircut', 'wore_selected_outfit', 'completed_occasion_prep', 'tried_grooming_change', 'used_new_outfit_combo', 'other_appearance_action')",
            name="ck_style_actions_type",
        ),
        CheckConstraint(
            "date_precision IN ('exact', 'approximate', 'unknown')",
            name="ck_style_actions_date_precision",
        ),
        CheckConstraint(
            "(date_precision = 'exact' AND occurred_on IS NOT NULL) OR (date_precision != 'exact' AND occurred_on IS NULL)",
            name="ck_style_actions_date_consistency",
        ),
        CheckConstraint("explicitly_confirmed = true", name="ck_style_actions_confirmed"),
        CheckConstraint("source = 'customer_reported'", name="ck_style_actions_source"),
        CheckConstraint(
            "lifecycle_state IN ('active', 'corrected', 'withdrawn')",
            name="ck_style_actions_lifecycle",
        ),
        CheckConstraint("version >= 1", name="ck_style_actions_version"),
        UniqueConstraint("id", "user_id", name="uq_style_actions_id_user"),
        ForeignKeyConstraint(
            ["challenge_id", "user_id"],
            ["style_challenges.id", "style_challenges.user_id"],
            name="fk_style_actions_challenge_owner",
        ),
        Index("ix_style_actions_user_lifecycle", "user_id", "lifecycle_state", "recorded_at"),
        Index(
            "uq_style_actions_user_idempotency",
            "user_id",
            "idempotency_key",
            unique=True,
            postgresql_where=text("idempotency_key IS NOT NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, server_default=text("gen_random_uuid()"))
    user_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    action_type: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    goal_id: Mapped[Optional[UUID]] = mapped_column(Uuid, nullable=True)
    challenge_id: Mapped[Optional[UUID]] = mapped_column(Uuid, nullable=True)
    decision_id: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    linked_resource_id: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    linked_resource_type: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    linked_resource_revision: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    occurred_on: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    date_precision: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'unknown'"))
    approximate_period: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    explicitly_confirmed: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    source: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'customer_reported'"))
    lifecycle_state: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'active'"))
    correction_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    corrected_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    withdrawn_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("1"))
    idempotency_key: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )



class StyleOutcomeRecord(Base):
    """Voluntary customer-reported outcome associated with an exact action (H05.5-D)."""

    __tablename__ = "style_outcome_records"
    __table_args__ = (
        CheckConstraint(
            "outcome IN ('satisfied', 'partially_satisfied', 'unsatisfied', 'prefer_not_to_answer')",
            name="ck_style_outcomes_choice",
        ),
        CheckConstraint(
            "feedback_note IS NULL OR char_length(feedback_note) <= 500",
            name="ck_style_outcomes_feedback_len",
        ),
        CheckConstraint(
            "lifecycle_state IN ('active', 'corrected', 'withdrawn')",
            name="ck_style_outcomes_lifecycle",
        ),
        CheckConstraint("version >= 1", name="ck_style_outcomes_version"),
        ForeignKeyConstraint(
            ["action_id", "user_id"],
            ["style_real_world_actions.id", "style_real_world_actions.user_id"],
            ondelete="CASCADE",
            name="fk_style_outcomes_action_owner",
        ),
        Index("ix_style_outcomes_user_action", "user_id", "action_id", "recorded_at"),
        Index(
            "uq_style_outcomes_active_action",
            "user_id",
            "action_id",
            unique=True,
            postgresql_where=text("lifecycle_state != 'withdrawn'"),
        ),
        Index(
            "uq_style_outcomes_user_idempotency",
            "user_id",
            "idempotency_key",
            unique=True,
            postgresql_where=text("idempotency_key IS NOT NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, server_default=text("gen_random_uuid()"))
    user_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    action_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    outcome: Mapped[str] = mapped_column(Text, nullable=False)
    feedback_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    purpose: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'personal_progress_reflection'")
    )
    provenance: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'customer_reported'")
    )
    lifecycle_state: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'active'"))
    correction_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    corrected_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    withdrawn_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("1"))
    idempotency_key: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )



class StyleRoutine(Base):
    """Customer-controlled style routine with schedule revisions (H05.5-C)."""

    __tablename__ = "style_routines"
    __table_args__ = (
        CheckConstraint("char_length(btrim(title)) BETWEEN 1 AND 200", name="ck_style_routines_title_len"),
        CheckConstraint("description IS NULL OR char_length(description) <= 500", name="ck_style_routines_desc_len"),
        CheckConstraint("lifecycle_state IN ('active', 'paused', 'archived')", name="ck_style_routines_lifecycle"),
        CheckConstraint("source IN ('user', 'accepted_suggestion')", name="ck_style_routines_source"),
        CheckConstraint("current_schedule_revision >= 1", name="ck_style_routines_sched_rev"),
        CheckConstraint("version >= 1", name="ck_style_routines_version"),
        UniqueConstraint("id", "user_id", name="uq_style_routines_id_user"),
        Index("ix_style_routines_user_lifecycle", "user_id", "lifecycle_state", "created_at"),
        Index(
            "uq_style_routines_user_idempotency",
            "user_id",
            "idempotency_key",
            unique=True,
            postgresql_where=text("idempotency_key IS NOT NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, server_default=text("gen_random_uuid()"))
    user_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    goal_id: Mapped[Optional[UUID]] = mapped_column(Uuid, nullable=True)
    linked_resource_id: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    linked_resource_type: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    linked_resource_revision: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    domain: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'general'"))
    source: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'user'"))
    explicitly_accepted: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    lifecycle_state: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'active'"))
    timezone: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'UTC'"))
    current_schedule_revision: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("1"))
    schedule_revisions: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False, server_default=text("'[]'::jsonb"))
    pause_periods: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False, server_default=text("'[]'::jsonb"))
    started_on: Mapped[date] = mapped_column(Date, nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("1"))
    idempotency_key: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )



class StyleRoutineCheckIn(Base):
    """Owner-scoped routine check-in ledger (`style_routine_check_ins`, H05.5-C)."""

    __tablename__ = "style_routine_check_ins"
    __table_args__ = (
        CheckConstraint("status IN ('completed', 'undone')", name="ck_style_routine_checkins_status"),
        CheckConstraint("schedule_revision >= 1", name="ck_style_routine_checkins_sched_rev"),
        CheckConstraint("version >= 1", name="ck_style_routine_checkins_version"),
        CheckConstraint(
            "correction_reason IS NULL OR char_length(correction_reason) <= 300",
            name="ck_style_routine_checkins_reason_len",
        ),
        UniqueConstraint("user_id", "routine_id", "scheduled_date", name="uq_style_routine_checkins_period"),
        ForeignKeyConstraint(
            ["routine_id", "user_id"],
            ["style_routines.id", "style_routines.user_id"],
            ondelete="CASCADE",
            name="fk_style_routine_checkins_routine_owner",
        ),
        Index("ix_style_routine_checkins_routine_date", "user_id", "routine_id", "scheduled_date"),
        Index(
            "uq_style_routine_checkins_user_idempotency",
            "user_id",
            "idempotency_key",
            unique=True,
            postgresql_where=text("idempotency_key IS NOT NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, server_default=text("gen_random_uuid()"))
    user_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    routine_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("style_routines.id", ondelete="CASCADE"), nullable=False
    )
    scheduled_date: Mapped[date] = mapped_column(Date, nullable=False)
    schedule_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'completed'"))
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    corrected_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    correction_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("1"))
    idempotency_key: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )



class RateLimitBucket(Base):
    """PostgreSQL-backed distributed rate-limit counter bucket (Migration 0039)."""

    __tablename__ = "rate_limit_buckets"
    __table_args__ = (
        Index("ix_rate_limit_buckets_window_start", "window_start"),
    )

    bucket_key: Mapped[str] = mapped_column(Text, primary_key=True, nullable=False)
    window_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    hit_count: Mapped[int] = mapped_column(Integer, nullable=False)


class StylePreparationTask(Base):
    """Owner-scoped preparation task linked to a StructuredGoal (Migration 0043)."""

    __tablename__ = "style_preparation_tasks"
    __table_args__ = (
        CheckConstraint(
            "char_length(btrim(title)) BETWEEN 1 AND 200",
            name="ck_style_prep_tasks_title_len",
        ),
        CheckConstraint(
            "description IS NULL OR char_length(description) <= 500",
            name="ck_style_prep_tasks_desc_len",
        ),
        CheckConstraint(
            "lifecycle_state IN ('active', 'archived')",
            name="ck_style_prep_tasks_lifecycle",
        ),
        CheckConstraint(
            "source IN ('user', 'qualified_template')",
            name="ck_style_prep_tasks_source",
        ),
        CheckConstraint("sort_order >= 0", name="ck_style_prep_tasks_sort_order"),
        CheckConstraint("version >= 1", name="ck_style_prep_tasks_version"),
        CheckConstraint(
            "(is_completed = false AND completed_at IS NULL) OR "
            "(is_completed = true AND completed_at IS NOT NULL)",
            name="ck_style_prep_tasks_completed_at",
        ),
        Index(
            "ix_style_preparation_tasks_user_goal",
            "user_id",
            "goal_id",
            "sort_order",
        ),
        Index(
            "uq_style_preparation_tasks_user_idempotency",
            "user_id",
            "idempotency_key",
            unique=True,
            postgresql_where=text("idempotency_key IS NOT NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )
    user_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    goal_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    lifecycle_state: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'active'")
    )
    is_completed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    source: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'user'")
    )
    linked_resource_id: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    linked_resource_type: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    linked_resource_revision: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    sort_order: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("1")
    )
    idempotency_key: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )



class ScanStylistContext(Base):
    __tablename__ = "scan_stylist_context"
    __table_args__ = (
        ForeignKeyConstraint(["user_id", "run_id"], ["analysis_runs.user_id", "analysis_runs.id"], ondelete="CASCADE"),
        CheckConstraint("jsonb_typeof(answers) = 'object'", name="ck_scan_stylist_answers"),
        CheckConstraint("version > 0", name="ck_scan_stylist_version"),
    )
    run_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    user_id: Mapped[UUID] = mapped_column(Uuid, nullable=False)
    answers: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("1"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


# --- Production visual catalogue persistence (Phase 2) ---

VISUAL_REVIEW_STATUSES: tuple[str, ...] = (
    "pending_review",
    "approved",
    "rejected",
    "rights_check_required",
)
VISUAL_PUBLICATION_STATUSES: tuple[str, ...] = (
    "not_published",
    "published",
    "unpublished",
)
VISUAL_STORAGE_STATUSES: tuple[str, ...] = (
    "not_stored",
    "available",
    "failed",
    "removed",
)


class VisualItem(Base):
    """Canonical provider-sourced visual catalogue item (metadata + lifecycle)."""

    __tablename__ = "visual_items"
    __table_args__ = (
        UniqueConstraint("provider", "provider_asset_id", name="uq_visual_items_provider_asset"),
        CheckConstraint(
            "review_status IN ('pending_review', 'approved', 'rejected', 'rights_check_required')",
            name="ck_visual_items_review_status",
        ),
        CheckConstraint(
            "publication_status IN ('not_published', 'published', 'unpublished')",
            name="ck_visual_items_publication_status",
        ),
        CheckConstraint("quality_score >= 0", name="ck_visual_items_quality_score_nonneg"),
        Index("ix_visual_items_status", "review_status", "publication_status"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid4, server_default=text("gen_random_uuid()")
    )
    provider: Mapped[str] = mapped_column(Text, nullable=False)
    provider_asset_id: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    categories: Mapped[list[str]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=list
    )
    tags: Mapped[list[str]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=list
    )
    creator: Mapped[str] = mapped_column(Text, nullable=False)
    quality_score: Mapped[int] = mapped_column(Integer, nullable=False)
    review_status: Mapped[str] = mapped_column(
        Text, nullable=False, default="pending_review", server_default=text("'pending_review'")
    )
    publication_status: Mapped[str] = mapped_column(
        Text, nullable=False, default="not_published", server_default=text("'not_published'")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )





class VisualAssetRow(Base):
    """Object-storage pointer and integrity metadata for a VisualItem or CatalogueEntry.

    Extended in VC-03A (migration 0053) to support 1:N images per entry with
    `asset_role`, `sort_order`, `alt_text`, and `collected_at`.
    """

    __tablename__ = "visual_assets"
    __table_args__ = (
        UniqueConstraint("object_key", name="uq_visual_assets_object_key"),
        CheckConstraint(
            "storage_status IN ('not_stored', 'available', 'failed', 'removed')",
            name="ck_visual_assets_storage_status",
        ),
        CheckConstraint("byte_size >= 0", name="ck_visual_assets_byte_size_nonneg"),
        CheckConstraint(
            "(pixel_width IS NULL AND pixel_height IS NULL) OR "
            "(pixel_width > 0 AND pixel_height > 0)",
            name="ck_visual_assets_pixel_dimensions",
        ),
        Index("ix_visual_assets_storage_status", "storage_status"),
        Index("ix_visual_assets_catalogue_entry", "catalogue_entry_id", "sort_order"),
        Index("ix_visual_assets_variant", "variant_id"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid4, server_default=text("gen_random_uuid()")
    )
    visual_item_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("visual_items.id", ondelete="CASCADE"), nullable=False
    )
    catalogue_entry_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid, ForeignKey("catalogue_entries.id", ondelete="SET NULL"), nullable=True
    )
    variant_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid, ForeignKey("product_variants.id", ondelete="SET NULL"), nullable=True
    )
    asset_role: Mapped[str] = mapped_column(
        Text, nullable=False, default="primary", server_default=text("'primary'")
    )
    sort_order: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    alt_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    view_role: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    pixel_width: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    pixel_height: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    collected_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    object_key: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    thumbnail_key: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    content_type: Mapped[str] = mapped_column(Text, nullable=False)
    byte_size: Mapped[int] = mapped_column(
        Integer().with_variant(BigInteger(), "postgresql"), nullable=False
    )
    checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    storage_status: Mapped[str] = mapped_column(
        Text, nullable=False, default="not_stored", server_default=text("'not_stored'")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )





class VisualProvenance(Base):
    """Source attribution, licensing, and rights-review record for a VisualItem."""

    __tablename__ = "visual_provenance"
    __table_args__ = (
        UniqueConstraint("visual_item_id", name="uq_visual_provenance_visual_item_id"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid4, server_default=text("gen_random_uuid()")
    )
    visual_item_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("visual_items.id", ondelete="CASCADE"), nullable=False
    )
    source_page_url: Mapped[str] = mapped_column(Text, nullable=False)
    provider: Mapped[str] = mapped_column(Text, nullable=False)
    license_label: Mapped[str] = mapped_column(Text, nullable=False)
    license_source_url: Mapped[str] = mapped_column(Text, nullable=False)
    attribution_text: Mapped[str] = mapped_column(Text, nullable=False)
    rights_status: Mapped[str] = mapped_column(Text, nullable=False)
    rights_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )




# ---------------------------------------------------------------------------
# Unified Catalogue Architecture V1 (VC-03A, migration 0053)
# ---------------------------------------------------------------------------


class CatalogueImportBatch(Base):
    """Tracks bulk workbook import batches and idempotency digests."""

    __tablename__ = "catalogue_import_batches"

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid4, server_default=text("gen_random_uuid()")
    )
    source_filename: Mapped[str] = mapped_column(Text, nullable=False)
    file_sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    dry_run: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="validated")
    actor_id: Mapped[str] = mapped_column(Text, nullable=False)
    report_json: Mapped[dict] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=dict
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class CatalogueEntry(Base):
    """Unified identity & lifecycle envelope spanning Families A-E."""

    __tablename__ = "catalogue_entries"
    __table_args__ = (
        UniqueConstraint("collection_code", name="uq_catalogue_entries_collection_code"),
        CheckConstraint(
            "content_family IN ('A', 'B', 'C', 'D', 'E')",
            name="ck_catalogue_entries_family",
        ),
        CheckConstraint(
            "review_status IN ('pending_review', 'approved', 'rejected', 'rights_check_required')",
            name="ck_catalogue_entries_review_status",
        ),
        CheckConstraint(
            "publication_status IN ('not_published', 'published', 'unpublished', 'archived')",
            name="ck_catalogue_entries_publication_status",
        ),
        CheckConstraint("version >= 1", name="ck_catalogue_entries_version_pos"),
        Index(
            "ix_catalogue_entries_filter",
            "content_family",
            "primary_category",
            "publication_status",
            "review_status",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid4, server_default=text("gen_random_uuid()")
    )
    collection_code: Mapped[str] = mapped_column(Text, nullable=False)
    content_family: Mapped[str] = mapped_column(String(1), nullable=False)
    primary_category: Mapped[str] = mapped_column(Text, nullable=False)
    primary_subcategory: Mapped[str] = mapped_column(Text, nullable=False)
    secondary_tags: Mapped[list[str]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=list
    )
    title: Mapped[str] = mapped_column(Text, nullable=False)
    subtitle: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    short_description: Mapped[str] = mapped_column(Text, nullable=False)
    surface_targets: Mapped[list[str]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"),
        nullable=False,
        default=lambda: ["discover"],
    )
    source_layer: Mapped[str] = mapped_column(
        Text, nullable=False, default="editorial_judgment"
    )
    review_status: Mapped[str] = mapped_column(
        Text, nullable=False, default="pending_review", server_default=text("'pending_review'")
    )
    publication_status: Mapped[str] = mapped_column(
        Text, nullable=False, default="not_published", server_default=text("'not_published'")
    )
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default=text("1")
    )
    extension_payload: Mapped[dict] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=dict
    )
    target_product_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid, ForeignKey("products.id", ondelete="SET NULL"), nullable=True
    )
    target_visual_item_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid, ForeignKey("visual_items.id", ondelete="SET NULL"), nullable=True
    )
    target_look_code: Mapped[Optional[str]] = mapped_column(
        Text, ForeignKey("looks.code", ondelete="SET NULL"), nullable=True
    )
    import_batch_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid, ForeignKey("catalogue_import_batches.id", ondelete="SET NULL"), nullable=True
    )
    created_by: Mapped[str] = mapped_column(Text, nullable=False)
    updated_by: Mapped[str] = mapped_column(Text, nullable=False)
    reviewed_by: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    unpublished_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )




class CatalogueKnowledgeMapping(Base):
    """Links a CatalogueEntry to an existing M3 canonical doc_id (read-only ref)."""

    __tablename__ = "catalogue_knowledge_mappings"
    __table_args__ = (
        UniqueConstraint(
            "entry_id", "canonical_doc_id", name="uq_catalogue_knowledge_mapping"
        ),
        Index("ix_catalogue_knowledge_doc_id", "canonical_doc_id"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid4, server_default=text("gen_random_uuid()")
    )
    entry_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("catalogue_entries.id", ondelete="CASCADE"), nullable=False
    )
    canonical_doc_id: Mapped[str] = mapped_column(Text, nullable=False)
    mapping_role: Mapped[str] = mapped_column(Text, nullable=False, default="primary")
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_by: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class LookComponent(Base):
    """Normalized component composition for Family C looks and hair+beard combos."""

    __tablename__ = "look_components"
    __table_args__ = (
        UniqueConstraint(
            "look_entry_id", "slot_name", "component_entry_id",
            name="uq_look_components_slot_entry",
        ),
        Index("ix_look_components_look", "look_entry_id", "sort_order"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid4, server_default=text("gen_random_uuid()")
    )
    look_entry_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("catalogue_entries.id", ondelete="CASCADE"), nullable=False
    )
    component_entry_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid, ForeignKey("catalogue_entries.id", ondelete="SET NULL"), nullable=True
    )
    slot_name: Mapped[str] = mapped_column(Text, nullable=False)
    is_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    placeholder_label: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class CatalogueRevision(Base):
    """Append-only revision snapshot history for a CatalogueEntry."""

    __tablename__ = "catalogue_revisions"
    __table_args__ = (
        Index("ix_catalogue_revisions_entry", "entry_id", "version"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid4, server_default=text("gen_random_uuid()")
    )
    entry_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("catalogue_entries.id", ondelete="CASCADE"), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    action: Mapped[str] = mapped_column(Text, nullable=False)
    actor_id: Mapped[str] = mapped_column(Text, nullable=False)
    diff_summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    snapshot_json: Mapped[dict] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=dict
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class CatalogueAuditEvent(Base):
    """Accountable admin audit trail derived from authenticated operator context."""

    __tablename__ = "catalogue_audit_events"
    __table_args__ = (
        Index("ix_catalogue_audit_created", "created_at"),
        Index("ix_catalogue_audit_target", "target_type", "target_id"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid4, server_default=text("gen_random_uuid()")
    )
    actor_id: Mapped[str] = mapped_column(Text, nullable=False)
    action: Mapped[str] = mapped_column(Text, nullable=False)
    target_type: Mapped[str] = mapped_column(Text, nullable=False)
    target_id: Mapped[str] = mapped_column(Text, nullable=False)
    details_json: Mapped[dict] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=dict
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class ProductMatchCandidate(Base):
    """Uncertain cross-retailer product match awaiting founder review (BHI-04 / WP-01)."""

    __tablename__ = "product_match_candidates"
    __table_args__ = (
        CheckConstraint(
            "match_status IN ('EXACT_MATCH','POSSIBLE_MATCH','SIMILAR_PRODUCT','NO_MATCH','CONFLICT')",
            name="ck_pmc_match_status",
        ),
        CheckConstraint(
            "review_status IN ('pending_review','approved_exact','approved_similar','rejected')",
            name="ck_pmc_review_status",
        ),
        CheckConstraint(
            "similarity_score >= 0 AND similarity_score <= 1",
            name="ck_pmc_similarity_range",
        ),
        Index("ix_pmc_review_status", "review_status", "created_at"),
        Index("ix_pmc_candidate_product", "candidate_product_id"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid4, server_default=text("gen_random_uuid()")
    )
    source_name: Mapped[str] = mapped_column(Text, nullable=False)
    source_product_id: Mapped[str] = mapped_column(Text, nullable=False)
    candidate_product_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    candidate_variant_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid, ForeignKey("product_variants.id", ondelete="SET NULL"), nullable=True
    )
    match_status: Mapped[str] = mapped_column(Text, nullable=False)
    similarity_score: Mapped[float] = mapped_column(Numeric(5, 4), nullable=False)
    evidence_json: Mapped[dict] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=dict
    )
    normalized_fields_json: Mapped[dict] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=dict
    )
    conflict_reasons_json: Mapped[list] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=list
    )
    review_status: Mapped[str] = mapped_column(
        Text, nullable=False, default="pending_review", server_default=text("'pending_review'")
    )
    reviewer_id: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )




class AcquisitionCampaign(Base):
    """AFC-10.1 / DEC-085 — Persistent PostgreSQL-backed collection campaign."""

    __tablename__ = "acquisition_campaigns"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending','queued','running','paused','awaiting_source_authorization',"
            "'completed','failed','cancelled','blocked')",
            name="ck_acq_campaigns_status",
        ),
        CheckConstraint("target_quantity > 0", name="ck_acq_campaigns_target_qty_pos"),
        CheckConstraint("automation_mode IN ('mode_1','mode_2')", name="ck_acq_campaigns_mode"),
        Index("ix_acq_campaigns_status_prio", "status", "priority", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, server_default=text("gen_random_uuid()"))
    campaign_code: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'pending'"))
    content_family: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'A'"))
    primary_category: Mapped[str] = mapped_column(Text, nullable=False)
    primary_subcategory: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    target_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    budget_min: Mapped[Optional[float]] = mapped_column(Numeric(12, 2), nullable=True)
    budget_max: Mapped[Optional[float]] = mapped_column(Numeric(12, 2), nullable=True)
    source_id: Mapped[str] = mapped_column(Text, nullable=False)
    source_authorization_ref: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    automation_mode: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'mode_2'"))
    constraints_json: Mapped[dict] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=dict
    )
    priority: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("100"))
    created_by: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )


class AcquisitionJob(Base):
    """AFC-10.1 / DEC-085 — Persistent per-item acquisition job with worker lease fencing."""

    __tablename__ = "acquisition_jobs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending','queued','running','paused','retry_scheduled',"
            "'awaiting_evidence','awaiting_source_authorization','awaiting_founder_review',"
            "'completed','failed','cancelled','blocked')",
            name="ck_acq_jobs_status",
        ),
        CheckConstraint(
            "checkpoint_stage IN ('planned','acquired','visual_checked','identity_resolved',"
            "'enriched','quality_assessed','draft_saved','reviewed')",
            name="ck_acq_jobs_checkpoint",
        ),
        CheckConstraint("attempt_count >= 0", name="ck_acq_jobs_attempt_nonneg"),
        CheckConstraint("max_attempts >= 1", name="ck_acq_jobs_max_attempt_pos"),
        CheckConstraint(
            "last_error_summary IS NULL OR char_length(last_error_summary) <= 2000",
            name="ck_acq_jobs_err_len",
        ),
        Index("ix_acq_jobs_campaign_status", "campaign_id", "status"),
        Index("ix_acq_jobs_claimable", "status", "next_retry_at", "lease_expires_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, server_default=text("gen_random_uuid()"))
    campaign_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("acquisition_campaigns.id", ondelete="CASCADE"), nullable=False
    )
    idempotency_key: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    source_id: Mapped[str] = mapped_column(Text, nullable=False)
    source_product_id: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'pending'"))
    checkpoint_stage: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'planned'"))
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("3"))
    next_retry_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_permanent_failure: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    last_error_code: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    last_error_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    lease_owner: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    lease_token: Mapped[Optional[UUID]] = mapped_column(Uuid, nullable=True)
    lease_expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    catalogue_entry_id: Mapped[Optional[UUID]] = mapped_column(
        Uuid, ForeignKey("catalogue_entries.id", ondelete="SET NULL"), nullable=True
    )
    payload_json: Mapped[dict] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=dict
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
