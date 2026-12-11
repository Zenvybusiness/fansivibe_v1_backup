"""Behavioral Learning, Feedback and History Intelligence (Module 4 — D4.5).

Pure Python (BA-3: no FastAPI, no SQLAlchemy, no HTTP, no DB/file I/O,
no environment reads, no hidden wall-clock calls, and no imports from
`app.application` or `app.infrastructure`).

Design boundaries (D4.5):
- Reuses D1 `ContextBuildResult`, `DecisionContext`, `OwnerScope`,
  `OwnerIsolationError`, `LearningControls`, and `SignalResolutionOutcome`.
- Reuses E7A (`BehavioralEvidence`), E7B (`FavoriteTransition`, `suggest`,
  `MIN_TARGETS`, `FRESHNESS`, `MAX_TRANSITIONS`), E7C (`LearningControls`),
  and existing `SavedLookRecord`, `FeedbackEventRecord`, `WearEventRecord`,
  `DiscoveryEventRecord`, `WardrobeItemRecord`, and `WardrobeAffinityContext`.
- Distinguishes signal retrieval, signal eligibility, evidence interpretation,
  actual preference evaluation influence, legacy score influence, and
  production decision influence (all K8–K14 production gates remain dormant).
- Never treats viewing/clicking/impressions as liking, saving an outfit as
  preference for every component, skipping as dislike, or isolated
  interactions as permanent preferences.
- Never overrides explicit preferences, dislikes, exclusions, practical
  restrictions, explicit corrections, cleared preferences, or POL-19/POL-20
  boundaries.
- Never activates attribute history or mutates stored preferences.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from types import MappingProxyType
from typing import Any

from app.domain.behavioral_evidence import BehavioralEvidence
from app.domain.learning_controls import LearningControls
from app.domain.ports.repositories import (
    DiscoveryEventRecord,
    FeedbackEventRecord,
    SavedLookRecord,
    WardrobeItemRecord,
    WearEventRecord,
)
from app.domain.preference_suggestions import (
    DISMISSALS_KEY,
    FRESHNESS,
    MAX_TRANSITIONS,
    MIN_TARGETS,
    REMOVALS_KEY,
    FavoriteTransition,
    dismissals as extract_e7b_dismissals,
    suggest as suggest_e7b_preferences,
)
from app.domain.services.appearance_evaluation import (
    DimensionEvaluation,
    INFORMATION_AVAILABLE,
    NOT_EVALUATED,
    POLICY_BLOCKED,
)
from app.domain.services.context_builder import OwnerIsolationError
from app.domain.services.decision_context import OwnerScope, _freeze_value
from app.domain.services.personalization import WardrobeAffinityContext


SIGNAL_MEANINGS: frozenset[str] = frozenset(
    {
        "explicit_preference",
        "explicit_recommendation_feedback",
        "positive_behavioral_evidence",
        "negative_behavioral_evidence",
        "exposure_or_interaction",
        "repeated_usage",
        "ambiguous_behavior",
        "missing_evidence",
    }
)

_EXPOSURE_EVENT_TYPES: frozenset[str] = frozenset(
    {
        "product_click",
        "product_view",
        "impression",
        "offer_click",
        "look_view",
        "view",
        "click",
        "tap",
    }
)

_SKIP_EVENT_TYPES: frozenset[str] = frozenset(
    {
        "skip",
        "skipped",
        "dismiss",
        "dismissed",
    }
)


def _norm_raw(value: object) -> str | None:
    if value is None:
        return None
    cleaned = str(value).strip().lower()
    return cleaned or None


def _is_aware_datetime(value: object) -> bool:
    return isinstance(value, datetime) and value.utcoffset() is not None


def _extract_saved_look_component_ids(rec: SavedLookRecord) -> tuple[str, ...]:
    snapshot = getattr(rec, "snapshot", None)
    if not isinstance(snapshot, Mapping):
        return ()
    ids: list[str] = []
    seen: set[str] = set()
    for key in ("item_ids", "wardrobe_item_ids", "items", "garment_ids", "product_ids"):
        raw = snapshot.get(key)
        if isinstance(raw, (list, tuple, set)):
            for entry in raw:
                val = None
                if isinstance(entry, Mapping):
                    val = _norm_raw(entry.get("id") or entry.get("item_id") or entry.get("product_id"))
                else:
                    val = _norm_raw(entry)
                if val and val not in seen:
                    seen.add(val)
                    ids.append(val)
    return tuple(ids)


@dataclass(frozen=True)
class BehavioralSignalRecord:
    """Normalized, provenance-preserving behavioral signal record (D4.5)."""

    signal_id: str
    dedupe_key: str
    source: str
    signal_type: str
    meaning: str
    explicit_vs_inferred: str
    owner_id: str | None
    is_authenticated: bool
    guest_session_id: str | None
    timestamp: datetime | None
    candidate_identity: str | None
    candidate_identities: tuple[str, ...] = ()
    eligible: bool = False
    eligibility_reason: str = "not_evaluated"
    learning_enabled: bool = True
    cutoff_active: bool = False
    target_status: str = "resolved"
    grooming_journey: str | None = None
    attributes: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))
    limitations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "attributes", _freeze_value(self.attributes))


@dataclass(frozen=True)
class BehavioralConflictEntry:
    """Structured conflict involving behavioral evidence and explicit/other constraints."""

    conflict_kind: str
    source_a: str
    source_b: str
    evidence: tuple[str, ...] = ()
    policy_blocker: str | None = None


@dataclass(frozen=True)
class BehavioralEvaluationResult:
    """Pure-domain behavioral learning evaluation result (D4.5)."""

    owner_id: str | None
    is_authenticated: bool
    learning_controls: LearningControls
    learning_controls_classification: str
    attribute_history_enabled: bool
    behavioral_learning_applicability: DimensionEvaluation
    signals: tuple[BehavioralSignalRecord, ...] = ()
    eligible_signals: tuple[BehavioralSignalRecord, ...] = ()
    excluded_signals: tuple[BehavioralSignalRecord, ...] = ()
    duplicate_signals_dropped: int = 0
    candidate_bound_signals: tuple[BehavioralSignalRecord, ...] = ()
    candidate_positive_evidence: tuple[str, ...] = ()
    candidate_negative_evidence: tuple[str, ...] = ()
    candidate_exposure_only_evidence: tuple[str, ...] = ()
    candidate_repeated_usage_evidence: tuple[str, ...] = ()
    candidate_ambiguous_evidence: tuple[str, ...] = ()
    candidate_influence_summary: str = "no_candidate_behavioral_influence"
    signal_retrieval_count: int = 0
    signal_eligible_count: int = 0
    e7b_eligible_suggestions: tuple[str, ...] = ()
    e7b_dismissed_suggestions: tuple[str, ...] = ()
    e7b_removed_preferences: tuple[str, ...] = ()
    behavioral_conflicts: tuple[BehavioralConflictEntry, ...] = ()
    limitations: tuple[str, ...] = ()
    legacy_score_influence_applied: bool = False
    production_decision_influence_applied: bool = False


def validate_behavioral_owner_records(
    owner: OwnerScope,
    *,
    feedback_records: Sequence[FeedbackEventRecord] | None = None,
    wear_records: Sequence[WearEventRecord] | None = None,
    discovery_events: Sequence[DiscoveryEventRecord] | None = None,
    behavioral_evidence: Sequence[BehavioralEvidence] | None = None,
    favorite_transitions: Sequence[FavoriteTransition] | None = None,
) -> None:
    """Enforce fail-closed owner and guest session isolation across behavioral records."""
    if not owner.is_authenticated or not owner.owner_id:
        if feedback_records:
            raise OwnerIsolationError(
                "Guest personalization evaluation cannot accept persisted feedback_records."
            )
        if wear_records:
            raise OwnerIsolationError(
                "Guest personalization evaluation cannot accept persisted wear_records."
            )
        if behavioral_evidence:
            raise OwnerIsolationError(
                "Guest personalization evaluation cannot accept persisted behavioral_evidence."
            )
        if favorite_transitions:
            raise OwnerIsolationError(
                "Guest personalization evaluation cannot accept persisted favorite_transitions."
            )
        if discovery_events:
            for ev in discovery_events:
                if getattr(ev, "user_id", None) is not None:
                    raise OwnerIsolationError(
                        "Guest personalization evaluation cannot accept owner-scoped discovery_events."
                    )
                ev_gs = getattr(ev, "guest_session_id", None)
                if ev_gs is not None and owner.session_id and str(ev_gs) != str(owner.session_id):
                    raise OwnerIsolationError(
                        f"DiscoveryEventRecord guest_session_id {str(ev_gs)!r} does not match session {owner.session_id!r}."
                    )
        return

    owner_str = str(owner.owner_id)
    for rec in feedback_records or ():
        uid = getattr(rec, "user_id", None)
        if uid is not None and str(uid) != owner_str:
            raise OwnerIsolationError(
                f"FeedbackEventRecord owner {str(uid)!r} does not match OwnerScope {owner.owner_id!r}."
            )
    for rec in wear_records or ():
        uid = getattr(rec, "user_id", None)
        if uid is not None and str(uid) != owner_str:
            raise OwnerIsolationError(
                f"WearEventRecord owner {str(uid)!r} does not match OwnerScope {owner.owner_id!r}."
            )
    for rec in behavioral_evidence or ():
        uid = getattr(rec, "owner_id", None)
        if uid is not None and str(uid) != owner_str:
            raise OwnerIsolationError(
                f"BehavioralEvidence owner {str(uid)!r} does not match OwnerScope {owner.owner_id!r}."
            )
    for rec in discovery_events or ():
        uid = getattr(rec, "user_id", None)
        if uid is not None and str(uid) != owner_str:
            raise OwnerIsolationError(
                f"DiscoveryEventRecord owner {str(uid)!r} does not match OwnerScope {owner.owner_id!r}."
            )
        if uid is None and getattr(rec, "guest_session_id", None) is not None:
            raise OwnerIsolationError(
                "Authenticated owner evaluation cannot consume guest-scoped discovery_events."
            )


def _gate_timestamped_signal(
    owner: OwnerScope,
    learning: LearningControls,
    *timestamps: datetime | None,
) -> tuple[bool, str]:
    if not owner.is_authenticated:
        return False, "guest_context_isolated"
    if not learning.enabled:
        return False, "learning_disabled"
    if learning.cutoff is not None:
        valid_stamps = [ts for ts in timestamps if ts is not None]
        if not valid_stamps:
            return False, "undated_signal_excluded_under_cutoff"
        if not all(_is_aware_datetime(ts) for ts in valid_stamps):
            return False, "naive_timestamp_excluded_under_cutoff"
        if not learning.allows(*valid_stamps):
            return False, "at_or_before_cutoff"
    return True, "eligible_under_learning_controls"


def _gate_undated_signal(
    owner: OwnerScope,
    learning: LearningControls,
) -> tuple[bool, str]:
    if not owner.is_authenticated:
        return False, "guest_context_isolated"
    if not learning.enabled:
        return False, "learning_disabled"
    if not learning.allows_undated:
        return False, "undated_signal_excluded_under_cutoff"
    return True, "eligible_under_learning_controls"


def _classify_learning_controls(owner: OwnerScope, learning: LearningControls) -> str:
    if not owner.is_authenticated:
        return "guest_isolated"
    if not learning.enabled:
        return "disabled"
    if learning.cutoff is not None:
        return "enabled_with_cutoff"
    return "enabled_unbounded"


def evaluate_behavioral_signals(
    *,
    owner: OwnerScope,
    learning_controls: LearningControls,
    attribute_history_enabled: bool = False,
    saved_look_ids: Sequence[str] = (),
    saved_look_records: Sequence[SavedLookRecord] | None = None,
    favorite_product_ids: Sequence[str] = (),
    favorite_transitions: Sequence[FavoriteTransition] | None = None,
    feedback_signals: Sequence[Mapping[str, Any]] = (),
    feedback_records: Sequence[FeedbackEventRecord] | None = None,
    wear_records: Sequence[WearEventRecord] | None = None,
    discovery_events: Sequence[DiscoveryEventRecord] | None = None,
    behavioral_evidence: Sequence[BehavioralEvidence] | None = None,
    wardrobe_items: Sequence[WardrobeItemRecord] | None = None,
    wardrobe_affinity: WardrobeAffinityContext | None = None,
    candidate_id: str | None = None,
    candidate_kind: str | None = None,
    candidate_look_ids: Sequence[str] = (),
    candidate_component_ids: Sequence[str] = (),
    candidate_grooming_journey: str | None = None,
    candidate_colors: Sequence[str] = (),
    candidate_materials: Sequence[str] = (),
    raw_preferences: Mapping[str, Any] | None = None,
    evaluation_time: datetime | None = None,
    explicit_dislikes_and_exclusions: Mapping[str, Any] | None = None,
    cleared_fields: Sequence[str] = (),
    explicit_corrections: Mapping[str, Any] | None = None,
) -> BehavioralEvaluationResult:
    """Evaluate behavioral signals, LearningControls, deduplication, and candidate binding."""
    validate_behavioral_owner_records(
        owner,
        feedback_records=feedback_records,
        wear_records=wear_records,
        discovery_events=discovery_events,
        behavioral_evidence=behavioral_evidence,
        favorite_transitions=favorite_transitions,
    )

    cutoff_active = learning_controls.cutoff is not None
    lc_class = _classify_learning_controls(owner, learning_controls)
    signals: list[BehavioralSignalRecord] = []
    seen_dedupe_keys: set[str] = set()
    duplicates_dropped = 0
    limitations: list[str] = []

    if attribute_history_enabled:
        limitations.append("attribute_history_not_activated_under_POL-20")

    def _add_signal(sig: BehavioralSignalRecord) -> None:
        nonlocal duplicates_dropped
        if sig.dedupe_key in seen_dedupe_keys:
            duplicates_dropped += 1
            return
        seen_dedupe_keys.add(sig.dedupe_key)
        signals.append(sig)

    # 1. Saved Look Records (timestamped) & raw saved_look_ids (undated)
    seen_saved_look_identities: set[str] = set()
    for rec in saved_look_records or ():
        lid = _norm_raw(getattr(rec, "look_id", None) or getattr(rec, "id", None))
        if not lid:
            continue
        if lid in seen_saved_look_identities:
            duplicates_dropped += 1
            continue
        seen_saved_look_identities.add(lid)
        stamp = getattr(rec, "saved_at", None) or getattr(rec, "created_at", None)
        elig, reason = _gate_timestamped_signal(owner, learning_controls, stamp)
        comp_ids = _extract_saved_look_component_ids(rec)
        _add_signal(
            BehavioralSignalRecord(
                signal_id=f"saved_look:{getattr(rec, 'id', lid)}",
                dedupe_key=f"saved_look:{lid}",
                source="saved_look",
                signal_type="saved_look",
                meaning="positive_behavioral_evidence",
                explicit_vs_inferred="explicit_save",
                owner_id=owner.owner_id,
                is_authenticated=owner.is_authenticated,
                guest_session_id=owner.session_id,
                timestamp=stamp if isinstance(stamp, datetime) else None,
                candidate_identity=lid,
                candidate_identities=comp_ids,
                eligible=elig,
                eligibility_reason=reason,
                learning_enabled=learning_controls.enabled,
                cutoff_active=cutoff_active,
                grooming_journey=_norm_raw(getattr(rec, "source_context", None)),
                limitations=("saved_outfit_does_not_establish_all_components",),
            )
        )

    for raw_lid in saved_look_ids or ():
        lid = _norm_raw(raw_lid)
        if not lid:
            continue
        if lid in seen_saved_look_identities:
            duplicates_dropped += 1
            continue
        seen_saved_look_identities.add(lid)
        elig, reason = _gate_undated_signal(owner, learning_controls)
        _add_signal(
            BehavioralSignalRecord(
                signal_id=f"saved_look_id:{lid}",
                dedupe_key=f"saved_look:{lid}",
                source="saved_look",
                signal_type="saved_look",
                meaning="positive_behavioral_evidence",
                explicit_vs_inferred="explicit_save",
                owner_id=owner.owner_id,
                is_authenticated=owner.is_authenticated,
                guest_session_id=owner.session_id,
                timestamp=None,
                candidate_identity=lid,
                eligible=elig,
                eligibility_reason=reason,
                learning_enabled=learning_controls.enabled,
                cutoff_active=cutoff_active,
                limitations=(
                    "undated_saved_look_id",
                    "saved_outfit_does_not_establish_all_components",
                ),
            )
        )

    # 2. Favorite Products (undated) & E7B FavoriteTransitions (timestamped)
    seen_fav_targets: set[str] = set()
    ordered_transitions = sorted(
        favorite_transitions or (),
        key=lambda tr: (
            1 if _is_aware_datetime(tr.observed_at) else 0,
            tr.observed_at.timestamp() if _is_aware_datetime(tr.observed_at) else 0.0,
            1 if _is_aware_datetime(tr.recorded_at) else 0,
            tr.recorded_at.timestamp() if _is_aware_datetime(tr.recorded_at) else 0.0,
        ),
        reverse=True,
    )
    for tr in ordered_transitions:
        tid = _norm_raw(tr.target)
        if not tid:
            continue
        if tid in seen_fav_targets:
            # Latest transition per target wins (E7B contract)
            duplicates_dropped += 1
            continue
        seen_fav_targets.add(tid)
        elig, reason = _gate_timestamped_signal(
            owner, learning_controls, tr.observed_at, tr.recorded_at
        )
        if elig and evaluation_time is not None and _is_aware_datetime(tr.observed_at):
            if not (evaluation_time - FRESHNESS <= tr.observed_at <= evaluation_time):
                elig = False
                reason = "outside_e7b_90_day_freshness_window"
        sig_type = "product_save" if tr.active else "product_unsave"
        meaning = "positive_behavioral_evidence" if tr.active else "negative_behavioral_evidence"
        _add_signal(
            BehavioralSignalRecord(
                signal_id=f"favorite_transition:{tid}",
                dedupe_key=f"favorite_target:{tid}",
                source="favorite_transition",
                signal_type=sig_type,
                meaning=meaning,
                explicit_vs_inferred="explicit_save" if tr.active else "inferred_affinity",
                owner_id=owner.owner_id,
                is_authenticated=owner.is_authenticated,
                guest_session_id=owner.session_id,
                timestamp=tr.observed_at,
                candidate_identity=tid,
                eligible=elig,
                eligibility_reason=reason,
                learning_enabled=learning_controls.enabled,
                cutoff_active=cutoff_active,
                attributes=tr.attributes or {},
                limitations=("e7b_requires_3_distinct_available_products_in_90d",),
            )
        )

    for raw_pid in favorite_product_ids or ():
        pid = _norm_raw(raw_pid)
        if not pid:
            continue
        if pid in seen_fav_targets:
            duplicates_dropped += 1
            continue
        seen_fav_targets.add(pid)
        elig, reason = _gate_undated_signal(owner, learning_controls)
        _add_signal(
            BehavioralSignalRecord(
                signal_id=f"favorite_product:{pid}",
                dedupe_key=f"favorite_target:{pid}",
                source="favorite_product",
                signal_type="favorite_product",
                meaning="positive_behavioral_evidence",
                explicit_vs_inferred="explicit_save",
                owner_id=owner.owner_id,
                is_authenticated=owner.is_authenticated,
                guest_session_id=owner.session_id,
                timestamp=None,
                candidate_identity=pid,
                eligible=elig,
                eligibility_reason=reason,
                learning_enabled=learning_controls.enabled,
                cutoff_active=cutoff_active,
                limitations=("undated_favorite_product_id",),
            )
        )

    # 3. FeedbackEventRecords & ContextBuilder feedback_signals
    saved_look_items_by_id: dict[str, tuple[str, ...]] = {}
    for rec in saved_look_records or ():
        cids = _extract_saved_look_component_ids(rec)
        if getattr(rec, "id", None) is not None:
            saved_look_items_by_id[str(rec.id).lower()] = cids
        if getattr(rec, "look_id", None):
            saved_look_items_by_id[str(rec.look_id).lower()] = cids

    for fb in feedback_records or ():
        rating = _norm_raw(getattr(fb, "rating", None)) or "unknown"
        target_id = _norm_raw(
            getattr(fb, "target_look_id", None) or getattr(fb, "target_saved_look_id", None)
        )
        stamp = getattr(fb, "occurred_at", None)
        elig, reason = _gate_timestamped_signal(owner, learning_controls, stamp)
        if rating == "like":
            sig_type = "feedback_like"
            meaning = "explicit_recommendation_feedback"
            sig_lims: tuple[str, ...] = ()
        elif rating == "dislike":
            sig_type = "feedback_dislike"
            meaning = "explicit_recommendation_feedback"
            sig_lims = ()
        elif rating in _SKIP_EVENT_TYPES:
            sig_type = f"feedback_{rating}"
            meaning = "ambiguous_behavior"
            sig_lims = ("skip_not_interpreted_as_dislike",)
        else:
            sig_type = f"feedback_{rating}"
            meaning = "ambiguous_behavior"
            sig_lims = ("unrecognized_feedback_rating",)
        idem = getattr(fb, "idempotency_key", None)
        dedupe = f"feedback:{owner.owner_id}:{idem}" if idem else f"feedback_id:{fb.id}"
        comp_ids = saved_look_items_by_id.get(target_id or "", ())
        _add_signal(
            BehavioralSignalRecord(
                signal_id=f"feedback:{fb.id}",
                dedupe_key=dedupe,
                source="feedback",
                signal_type=sig_type,
                meaning=meaning,
                explicit_vs_inferred="explicit_feedback" if rating in ("like", "dislike") else "ambiguous",
                owner_id=owner.owner_id,
                is_authenticated=owner.is_authenticated,
                guest_session_id=owner.session_id,
                timestamp=stamp if isinstance(stamp, datetime) else None,
                candidate_identity=target_id,
                candidate_identities=comp_ids,
                eligible=elig,
                eligibility_reason=reason,
                learning_enabled=learning_controls.enabled,
                cutoff_active=cutoff_active,
                limitations=sig_lims,
            )
        )

    for idx, raw_sig in enumerate(feedback_signals or ()):
        if not isinstance(raw_sig, Mapping):
            continue
        rating = _norm_raw(raw_sig.get("rating") or raw_sig.get("event_type") or raw_sig.get("signal_type")) or "unknown"
        target_id = _norm_raw(
            raw_sig.get("target_look_id")
            or raw_sig.get("target_saved_look_id")
            or raw_sig.get("target_id")
            or raw_sig.get("look_id")
            or raw_sig.get("product_id")
        )
        stamp = None
        for ts_key in ("occurred_at", "observed_at", "created_at", "timestamp"):
            val = raw_sig.get(ts_key)
            if isinstance(val, datetime):
                stamp = val
                break
            if isinstance(val, str):
                try:
                    stamp = datetime.fromisoformat(val)
                    break
                except ValueError:
                    pass
        elig, reason = _gate_timestamped_signal(owner, learning_controls, stamp)
        if rating == "like":
            sig_type = "feedback_like"
            meaning = "explicit_recommendation_feedback"
            sig_lims = ()
        elif rating == "dislike":
            sig_type = "feedback_dislike"
            meaning = "explicit_recommendation_feedback"
            sig_lims = ()
        elif rating in _SKIP_EVENT_TYPES:
            sig_type = f"feedback_{rating}"
            meaning = "ambiguous_behavior"
            sig_lims = ("skip_not_interpreted_as_dislike",)
        elif rating in _EXPOSURE_EVENT_TYPES:
            sig_type = rating
            meaning = "exposure_or_interaction"
            sig_lims = ("exposure_does_not_imply_preference",)
        else:
            sig_type = f"feedback_{rating}"
            meaning = "ambiguous_behavior"
            sig_lims = ("ambiguous_feedback_signal",)
        raw_id = raw_sig.get("id") or raw_sig.get("idempotency_key") or raw_sig.get("client_event_id")
        if raw_sig.get("idempotency_key"):
            dedupe = f"feedback:{owner.owner_id}:{raw_sig['idempotency_key']}"
        elif raw_id:
            dedupe = f"feedback_sig:{raw_id}"
        else:
            dedupe = f"feedback_raw:{idx}:{rating}:{target_id}:{stamp.isoformat() if stamp else 'none'}"
        _add_signal(
            BehavioralSignalRecord(
                signal_id=f"feedback_signal:{raw_id or idx}",
                dedupe_key=dedupe,
                source="feedback",
                signal_type=sig_type,
                meaning=meaning,
                explicit_vs_inferred=(
                    "explicit_feedback" if rating in ("like", "dislike")
                    else "exposure_or_interaction" if rating in _EXPOSURE_EVENT_TYPES
                    else "ambiguous"
                ),
                owner_id=owner.owner_id,
                is_authenticated=owner.is_authenticated,
                guest_session_id=owner.session_id,
                timestamp=stamp,
                candidate_identity=target_id,
                eligible=elig,
                eligibility_reason=reason,
                learning_enabled=learning_controls.enabled,
                cutoff_active=cutoff_active,
                limitations=sig_lims,
            )
        )

    # 4. WearEventRecords (deduplicated per wear_group_id + wardrobe_item_id)
    wear_group_items: dict[str, list[str]] = {}
    wear_group_stamps: dict[str, tuple[datetime | None, datetime | None]] = {}
    for we in wear_records or ():
        wid = _norm_raw(getattr(we, "wardrobe_item_id", None))
        gid = _norm_raw(getattr(we, "wear_group_id", None)) or str(we.id)
        if not wid:
            continue
        dedupe = f"wear:{gid}:{wid}"
        elig, reason = _gate_timestamped_signal(
            owner, learning_controls, getattr(we, "worn_at", None), getattr(we, "created_at", None)
        )
        if dedupe in seen_dedupe_keys:
            duplicates_dropped += 1
            continue
        wear_group_items.setdefault(gid, []).append(wid)
        wear_group_stamps.setdefault(gid, (getattr(we, "worn_at", None), getattr(we, "created_at", None)))
        _add_signal(
            BehavioralSignalRecord(
                signal_id=f"wear:{we.id}",
                dedupe_key=dedupe,
                source="wear",
                signal_type="wear_event",
                meaning="repeated_usage",
                explicit_vs_inferred="repeated_usage",
                owner_id=owner.owner_id,
                is_authenticated=owner.is_authenticated,
                guest_session_id=owner.session_id,
                timestamp=getattr(we, "worn_at", None),
                candidate_identity=wid,
                eligible=elig,
                eligibility_reason=reason,
                learning_enabled=learning_controls.enabled,
                cutoff_active=cutoff_active,
            )
        )

    # 5. DiscoveryEventRecords & E7A BehavioralEvidence
    for de in discovery_events or ():
        etype = _norm_raw(getattr(de, "event_type", None)) or "unknown"
        tid = _norm_raw(getattr(de, "product_id", None) or getattr(de, "target_id", None))
        stamp = getattr(de, "client_occurred_at", None)
        rec_at = getattr(de, "received_at", None)
        elig, reason = _gate_timestamped_signal(owner, learning_controls, stamp, rec_at)
        tstatus = "unverified" if getattr(de, "target_type", None) == "complete_look" else "resolved"
        if tstatus == "unverified":
            meaning = "ambiguous_behavior"
            ev_kind = "ambiguous"
            sig_lims = ("unverified_complete_look_target",)
        elif etype == "product_save":
            meaning = "positive_behavioral_evidence"
            ev_kind = "explicit_save"
            sig_lims = ()
        elif etype == "product_unsave":
            meaning = "negative_behavioral_evidence"
            ev_kind = "inferred_affinity"
            sig_lims = ()
        elif etype in _EXPOSURE_EVENT_TYPES:
            meaning = "exposure_or_interaction"
            ev_kind = "exposure_or_interaction"
            sig_lims = ("exposure_does_not_imply_preference",)
        elif etype in _SKIP_EVENT_TYPES:
            meaning = "ambiguous_behavior"
            ev_kind = "ambiguous"
            sig_lims = ("skip_not_interpreted_as_dislike",)
        else:
            meaning = "ambiguous_behavior"
            ev_kind = "ambiguous"
            sig_lims = ("unclassified_discovery_event",)
        _add_signal(
            BehavioralSignalRecord(
                signal_id=f"discovery:{de.id}",
                dedupe_key=f"discovery:{de.client_event_id}",
                source="discovery",
                signal_type=etype,
                meaning=meaning,
                explicit_vs_inferred=ev_kind,
                owner_id=owner.owner_id,
                is_authenticated=owner.is_authenticated,
                guest_session_id=str(de.guest_session_id) if de.guest_session_id else owner.session_id,
                timestamp=stamp,
                candidate_identity=tid,
                eligible=elig,
                eligibility_reason=reason,
                learning_enabled=learning_controls.enabled,
                cutoff_active=cutoff_active,
                target_status=tstatus,
                limitations=sig_lims,
            )
        )

    for be in behavioral_evidence or ():
        etype = _norm_raw(be.event_type) or "unknown"
        tid = _norm_raw(be.product_id or be.catalog_look_id or be.target_id)
        elig, reason = _gate_timestamped_signal(owner, learning_controls, be.observed_at, be.recorded_at)
        if be.target_status in ("unavailable", "unverified", "unknown"):
            meaning = "missing_evidence" if be.target_status == "unavailable" else "ambiguous_behavior"
            ev_kind = "ambiguous"
            sig_lims = (f"target_status_{be.target_status}",)
        elif be.meaning == "explicit_feedback" and _norm_raw(be.rating) in ("like", "dislike"):
            meaning = "explicit_recommendation_feedback"
            ev_kind = "explicit_feedback"
            etype = f"feedback_{_norm_raw(be.rating)}"
            sig_lims = ()
        elif etype == "product_save":
            meaning = "positive_behavioral_evidence"
            ev_kind = "explicit_save"
            sig_lims = ()
        elif etype == "product_unsave":
            meaning = "negative_behavioral_evidence"
            ev_kind = "inferred_affinity"
            sig_lims = ()
        elif etype in _EXPOSURE_EVENT_TYPES:
            meaning = "exposure_or_interaction"
            ev_kind = "exposure_or_interaction"
            sig_lims = ("exposure_does_not_imply_preference",)
        else:
            meaning = "ambiguous_behavior"
            ev_kind = "ambiguous"
            sig_lims = ("ambiguous_behavioral_evidence",)
        _add_signal(
            BehavioralSignalRecord(
                signal_id=f"e7a:{be.id}",
                dedupe_key=f"e7a:{be.source}:{be.id}",
                source=be.source,
                signal_type=etype,
                meaning=meaning,
                explicit_vs_inferred=ev_kind,
                owner_id=str(be.owner_id),
                is_authenticated=owner.is_authenticated,
                guest_session_id=owner.session_id,
                timestamp=be.observed_at,
                candidate_identity=tid,
                eligible=elig,
                eligibility_reason=reason,
                learning_enabled=learning_controls.enabled,
                cutoff_active=cutoff_active,
                target_status=be.target_status,
                limitations=sig_lims,
            )
        )

    # 6. Wardrobe item favorites (undated)
    seen_wardrobe_ids: set[str] = set()
    for witem in wardrobe_items or ():
        wid = _norm_raw(getattr(witem, "id", None))
        if not wid:
            continue
        if wid in seen_wardrobe_ids:
            duplicates_dropped += 1
            continue
        seen_wardrobe_ids.add(wid)
        if getattr(witem, "is_favorite", False):
            elig, reason = _gate_undated_signal(owner, learning_controls)
            _add_signal(
                BehavioralSignalRecord(
                    signal_id=f"wardrobe_favorite:{wid}",
                    dedupe_key=f"wardrobe_favorite:{wid}",
                    source="wardrobe",
                    signal_type="wardrobe_favorite",
                    meaning="positive_behavioral_evidence",
                    explicit_vs_inferred="inferred_affinity",
                    owner_id=owner.owner_id,
                    is_authenticated=owner.is_authenticated,
                    guest_session_id=owner.session_id,
                    timestamp=None,
                    candidate_identity=wid,
                    eligible=elig,
                    eligibility_reason=reason,
                    learning_enabled=learning_controls.enabled,
                    cutoff_active=cutoff_active,
                    limitations=("undated_wardrobe_favorite",),
                )
            )

    eligible_sigs = tuple(s for s in signals if s.eligible)
    excluded_sigs = tuple(s for s in signals if not s.eligible)

    # E7B suggestion check (reusing preference_suggestions.suggest without mutating preferences)
    e7b_suggestions: tuple[str, ...] = ()
    e7b_dismissed: tuple[str, ...] = ()
    e7b_removed: tuple[str, ...] = ()
    if raw_preferences is not None:
        raw_prefs_dict = dict(raw_preferences)
        d_map = extract_e7b_dismissals(raw_prefs_dict, DISMISSALS_KEY)
        r_map = extract_e7b_dismissals(raw_prefs_dict, REMOVALS_KEY)
        e7b_dismissed = tuple(
            f"{grp}:{val}" for grp in sorted(d_map) for val in d_map[grp]
        )
        e7b_removed = tuple(
            f"{grp}:{val}" for grp in sorted(r_map) for val in r_map[grp]
        )
    if (
        owner.is_authenticated
        and learning_controls.enabled
        and favorite_transitions
        and evaluation_time is not None
        and raw_preferences is not None
    ):
        if len(favorite_transitions) > MAX_TRANSITIONS:
            limitations.append("e7b_max_transitions_exceeded")
        else:
            try:
                from uuid import UUID

                owner_uuid = UUID(str(owner.owner_id))
                sugs = suggest_e7b_preferences(
                    owner_uuid,
                    dict(raw_preferences),
                    ordered_transitions,
                    evaluation_time,
                )
                e7b_suggestions = tuple(f"{s.group}:{s.value}" for s in sugs)
            except Exception:
                e7b_suggestions = ()
    if e7b_suggestions:
        limitations.append("e7b_suggestion_is_not_accepted_preference")
    if favorite_transitions or e7b_suggestions or e7b_dismissed or e7b_removed:
        limitations.append("preference_suggestion_acceptance_history_unavailable")

    # Candidate binding (strict identity & D2 grooming isolation)
    cand_id_norm = _norm_raw(candidate_id)
    cand_look_set = {x for x in (_norm_raw(l) for l in candidate_look_ids) if x}
    if cand_id_norm:
        cand_look_set.add(cand_id_norm)
    cand_comp_set = {x for x in (_norm_raw(c) for c in candidate_component_ids) if x}
    is_general_grooming = candidate_kind == "grooming" or candidate_grooming_journey == "grooming"
    is_beard_journey = candidate_kind == "beard" or candidate_grooming_journey == "beard"

    bound_sigs: list[BehavioralSignalRecord] = []
    pos_ev: list[str] = []
    neg_ev: list[str] = []
    exp_ev: list[str] = []
    rep_ev: list[str] = []
    amb_ev: list[str] = []

    if candidate_id is not None or cand_look_set or cand_comp_set:
        for sig in eligible_sigs:
            if is_general_grooming and sig.grooming_journey == "beard":
                if "general_grooming_isolated_from_beard_behavioral_signals" not in limitations:
                    limitations.append("general_grooming_isolated_from_beard_behavioral_signals")
                continue
            if is_beard_journey and sig.grooming_journey == "grooming":
                if "beard_isolated_from_general_grooming_behavioral_signals" not in limitations:
                    limitations.append("beard_isolated_from_general_grooming_behavioral_signals")
                continue

            sig_id = sig.candidate_identity
            sig_ids = set(sig.candidate_identities)
            matched = False
            if sig.source == "saved_look":
                # Saving an outfit binds to the look identity, NOT to every component preference
                matched = bool(sig_id and sig_id in cand_look_set)
            elif sig.source in ("favorite_product", "favorite_transition", "discovery"):
                matched = bool(sig_id and (sig_id == cand_id_norm or sig_id in cand_comp_set))
            elif sig.source == "feedback":
                if sig_id and (sig_id in cand_look_set or sig_id == cand_id_norm):
                    matched = True
                elif cand_comp_set and len(cand_comp_set & sig_ids) >= 2:
                    matched = True
            elif sig.source == "wear":
                if sig_id and (sig_id == cand_id_norm or sig_id in cand_comp_set):
                    matched = True
            elif sig.source == "wardrobe":
                matched = bool(sig_id and (sig_id == cand_id_norm or sig_id in cand_comp_set))

            if not matched:
                continue

            bound_sigs.append(sig)
            tag = f"{sig.source}:{sig.signal_type}:{sig.candidate_identity}"
            if sig.meaning in ("positive_behavioral_evidence",) or sig.signal_type == "feedback_like":
                pos_ev.append(tag)
            elif sig.meaning in ("negative_behavioral_evidence",) or sig.signal_type == "feedback_dislike":
                neg_ev.append(tag)
            elif sig.meaning == "exposure_or_interaction":
                exp_ev.append(tag)
            elif sig.meaning == "repeated_usage":
                rep_ev.append(tag)
            elif sig.meaning in ("ambiguous_behavior", "missing_evidence"):
                amb_ev.append(tag)

        # Also check wear-group combination overlap (>= 2 items worn together)
        if owner.is_authenticated and learning_controls.enabled and cand_comp_set:
            for gid, items in sorted(wear_group_items.items()):
                stamps = wear_group_stamps.get(gid, (None, None))
                elig, _ = _gate_timestamped_signal(owner, learning_controls, *stamps)
                if not elig:
                    continue
                item_set = set(items)
                if len(item_set) >= 2 and (
                    item_set == cand_comp_set or len(item_set & cand_comp_set) >= 2
                ):
                    rep_ev.append(f"wear_group:{gid}")

        # Wardrobe affinity attribute overlap (only when undated learning is allowed)
        if (
            owner.is_authenticated
            and learning_controls.allows_undated
            and wardrobe_affinity is not None
            and wardrobe_affinity.has_wardrobe
        ):
            cand_col_set = {c.strip().lower() for c in candidate_colors if c and c.strip()}
            cand_mat_set = {m.strip().lower() for m in candidate_materials if m and m.strip()}
            if cand_col_set & set(wardrobe_affinity.frequent_colors):
                rep_ev.append("wardrobe_affinity:frequent_color")
            if cand_col_set & set(wardrobe_affinity.favorite_colors):
                pos_ev.append("wardrobe_affinity:favorite_color")
            if cand_mat_set & set(wardrobe_affinity.frequent_materials):
                rep_ev.append("wardrobe_affinity:frequent_material")

    if len(bound_sigs) == 1 and bound_sigs[0].meaning in ("exposure_or_interaction", "positive_behavioral_evidence"):
        limitations.append("single_interaction_does_not_establish_permanent_preference")

    # Behavioral conflicts (contradictory signals & explicit clear/correction protection)
    conflicts: list[BehavioralConflictEntry] = []
    if pos_ev and neg_ev:
        conflicts.append(
            BehavioralConflictEntry(
                conflict_kind="conflicting_behavioral_signals",
                source_a="positive_behavioral_evidence",
                source_b="negative_behavioral_evidence",
                evidence=tuple([*pos_ev, *neg_ev]),
            )
        )

    # Check feedback conflicts on the same target across eligible feedback signals
    feedback_by_target: dict[str, set[str]] = {}
    for sig in eligible_sigs:
        if sig.source == "feedback" and sig.candidate_identity and sig.signal_type in ("feedback_like", "feedback_dislike"):
            feedback_by_target.setdefault(sig.candidate_identity, set()).add(sig.signal_type)
    for tid, ratings in sorted(feedback_by_target.items()):
        if len(ratings) > 1:
            conflicts.append(
                BehavioralConflictEntry(
                    conflict_kind="conflicting_behavioral_feedback_on_target",
                    source_a="feedback_like",
                    source_b="feedback_dislike",
                    evidence=(tid,),
                )
            )

    if cleared_fields and (e7b_suggestions or (wardrobe_affinity and wardrobe_affinity.has_wardrobe and learning_controls.allows_undated)):
        limitations.append("cleared_preference_not_restored_by_behavioral_evidence")
    if explicit_corrections and eligible_sigs:
        limitations.append("explicit_correction_protected_over_behavioral_evidence")

    # Build behavioral_learning_applicability DimensionEvaluation
    notes: list[str] = ["explicit_preferences_protected_over_inferred"]
    if cutoff_active:
        notes.append("learning_cutoff_active_undated_signals_suppressed")
    if attribute_history_enabled:
        notes.append("attribute_history_remains_inactive_POL-20")
    if duplicates_dropped:
        notes.append(f"duplicate_signals_dropped:{duplicates_dropped}")

    if not owner.is_authenticated:
        dim = DimensionEvaluation(
            dimension="behavioral_learning_applicability",
            status=NOT_EVALUATED,
            evidence_notes=("guest_context_isolated_from_persisted_learning",),
            reasons=("guest_behavioral_learning_not_applicable",),
        )
    elif not learning_controls.enabled:
        dim = DimensionEvaluation(
            dimension="behavioral_learning_applicability",
            status=POLICY_BLOCKED,
            consumed_personal_fields=("history_learning.learning_controls",),
            policy_blockers=("E7C_learning_disabled",),
            evidence_notes=tuple([*notes, "explicit_preferences_remain_protected"]),
            reasons=("behavioral_learning_disabled_by_owner_controls",),
        )
    elif eligible_sigs or (
        wardrobe_affinity is not None
        and wardrobe_affinity.has_wardrobe
        and learning_controls.allows_undated
        and (wardrobe_affinity.frequent_colors or wardrobe_affinity.frequent_materials)
    ):
        dim = DimensionEvaluation(
            dimension="behavioral_learning_applicability",
            status=INFORMATION_AVAILABLE,
            consumed_personal_fields=("history_learning.learning_controls",),
            evidence_notes=tuple(notes),
            reasons=("eligible_behavioral_signals_available_under_learning_controls",),
        )
    else:
        dim = DimensionEvaluation(
            dimension="behavioral_learning_applicability",
            status=NOT_EVALUATED,
            consumed_personal_fields=("history_learning.learning_controls",),
            evidence_notes=tuple(notes),
            reasons=("no_eligible_behavioral_signals",),
        )

    if not owner.is_authenticated:
        influence_summary = "guest_isolated_no_behavioral_influence"
    elif not learning_controls.enabled:
        influence_summary = "learning_disabled_no_behavioral_influence"
    elif pos_ev or neg_ev or rep_ev:
        influence_summary = "candidate_bound_behavioral_evidence_evaluated"
    elif exp_ev or amb_ev:
        influence_summary = "exposure_or_ambiguous_only_no_preference_influence"
    else:
        influence_summary = "no_candidate_behavioral_influence"

    return BehavioralEvaluationResult(
        owner_id=owner.owner_id,
        is_authenticated=owner.is_authenticated,
        learning_controls=learning_controls,
        learning_controls_classification=lc_class,
        attribute_history_enabled=attribute_history_enabled,
        behavioral_learning_applicability=dim,
        signals=tuple(signals),
        eligible_signals=eligible_sigs,
        excluded_signals=excluded_sigs,
        duplicate_signals_dropped=duplicates_dropped,
        candidate_bound_signals=tuple(bound_sigs),
        candidate_positive_evidence=tuple(pos_ev),
        candidate_negative_evidence=tuple(neg_ev),
        candidate_exposure_only_evidence=tuple(exp_ev),
        candidate_repeated_usage_evidence=tuple(rep_ev),
        candidate_ambiguous_evidence=tuple(amb_ev),
        candidate_influence_summary=influence_summary,
        signal_retrieval_count=len(signals),
        signal_eligible_count=len(eligible_sigs),
        e7b_eligible_suggestions=e7b_suggestions,
        e7b_dismissed_suggestions=e7b_dismissed,
        e7b_removed_preferences=e7b_removed,
        behavioral_conflicts=tuple(conflicts),
        limitations=tuple(dict.fromkeys(limitations)),
        legacy_score_influence_applied=False,
        production_decision_influence_applied=False,
    )
