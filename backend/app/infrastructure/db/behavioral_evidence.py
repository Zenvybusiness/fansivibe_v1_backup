"""Internal evidence read over the existing ledgers and current saved looks."""

from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import and_, cast, delete, func, select, update
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Session, load_only
from sqlalchemy import Text

from app.domain.attribute_history import BEHAVIORAL_EVIDENCE_RETENTION_DAYS
from app.domain.behavioral_evidence import BehavioralEvidence
from app.domain.learning_controls import KEY as LEARNING_KEY, LearningControls
from app.domain.preference_suggestions import MAX_TRANSITIONS, FavoriteTransition
from app.domain.style_preferences import catalog
from app.infrastructure.db.models import DiscoveryEvent, FeedbackEvents, LearningSignals, Product, SavedLooks, UserState, WardrobeWearGroups


def _canonical_id(value: str | None, group: str) -> str | None:
    code = value.strip().lower() if value else None
    return code if code and code in catalog()[group] else None


class BehavioralEvidenceReader:
    def __init__(self, session: Session) -> None:
        self._session = session

    def favorite_transitions(self, *, owner_id: UUID, since: datetime) -> list[FavoriteTransition]:
        if not isinstance(owner_id, UUID):
            raise ValueError("An authenticated owner UUID is required.")
        rows = self._session.execute(
            select(DiscoveryEvent.product_id, DiscoveryEvent.event_type,
                   DiscoveryEvent.client_occurred_at, Product.attributes, DiscoveryEvent.received_at)
            .join(Product, Product.id == DiscoveryEvent.product_id)
            .where(
                DiscoveryEvent.user_id == owner_id,
                DiscoveryEvent.guest_session_id.is_(None),
                DiscoveryEvent.target_type == "product",
                Product.availability.is_not(False),
                DiscoveryEvent.client_occurred_at >= since,
                DiscoveryEvent.event_type.in_(("product_save", "product_unsave")),
            )
            .order_by(DiscoveryEvent.client_occurred_at.desc(),
                      DiscoveryEvent.received_at.desc(), DiscoveryEvent.id.desc())
            .limit(MAX_TRANSITIONS + 1)
        )
        return [
            FavoriteTransition(product, kind == "product_save", stamp,
                               attrs if isinstance(attrs, dict) else None, received)
            for product, kind, stamp, attrs, received in rows
        ]

    def wear_observations(
        self,
        *,
        owner_id: UUID,
        controls: LearningControls,
        since: datetime | None = None,
        limit: int = 100,
    ) -> list[BehavioralEvidence]:
        """Read-only, consent- and cutoff-gated projection of actual wear groups.

        DEC-061 boundary: wear is always classified as ``meaning="observation"``
        (never ``explicit_feedback``) and is never promoted into a durable
        explicit preference or equated with liking every garment in the outfit.
        """
        if not isinstance(owner_id, UUID):
            raise ValueError("An authenticated owner UUID is required.")
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("Evidence limit must be between 1 and 100.")
        if not controls.enabled:
            return []
        filters = [WardrobeWearGroups.user_id == owner_id]
        if since is not None:
            filters.append(WardrobeWearGroups.worn_at >= since)
        rows = self._session.execute(
            select(
                WardrobeWearGroups.id,
                WardrobeWearGroups.user_id,
                WardrobeWearGroups.item_ids,
                WardrobeWearGroups.saved_look_id,
                WardrobeWearGroups.worn_at,
                WardrobeWearGroups.created_at,
            )
            .where(*filters)
            .order_by(WardrobeWearGroups.worn_at.desc(), WardrobeWearGroups.created_at.desc(), WardrobeWearGroups.id.desc())
            .limit(limit)
        ).all()
        evidence: list[BehavioralEvidence] = []
        for group_id, user_id, item_ids, saved_look_id, worn_at, created_at in rows:
            if not controls.allows(worn_at, created_at):
                continue
            normalized_items = tuple(sorted(str(item) for item in (item_ids or [])))
            has_saved_look = saved_look_id is not None
            evidence.append(
                BehavioralEvidence(
                    id=group_id,
                    owner_id=user_id,
                    source="wear",
                    event_type="outfit_worn" if has_saved_look else "items_worn",
                    meaning="observation",
                    observed_at=worn_at,
                    recorded_at=created_at,
                    target_type="saved_look" if has_saved_look else "wardrobe_group",
                    target_id=str(saved_look_id) if has_saved_look else str(group_id),
                    target_status="resolved",
                    saved_look_id=saved_look_id,
                    item_ids=normalized_items,
                )
            )
        return evidence

    def list_for_owner(self, *, owner_id: UUID, limit: int = 100) -> list[BehavioralEvidence]:
        if not isinstance(owner_id, UUID):
            raise ValueError("An authenticated owner UUID is required.")
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("Evidence limit must be between 1 and 100.")

        discovery = self._session.execute(
            select(
                DiscoveryEvent,
                Product.category,
                Product.subcategory,
                Product.availability,
                Product.attributes["color"].as_string(),
                Product.attributes["material"].as_string(),
            )
            .outerjoin(Product, Product.id == DiscoveryEvent.product_id)
            .options(load_only(
                DiscoveryEvent.id,
                DiscoveryEvent.user_id,
                DiscoveryEvent.event_type,
                DiscoveryEvent.target_type,
                DiscoveryEvent.target_id,
                DiscoveryEvent.product_id,
                DiscoveryEvent.surface,
                DiscoveryEvent.client_occurred_at,
                DiscoveryEvent.received_at,
                raiseload=True,
            ))
            .where(DiscoveryEvent.user_id == owner_id, DiscoveryEvent.guest_session_id.is_(None))
            .order_by(DiscoveryEvent.client_occurred_at.desc(), DiscoveryEvent.id.desc())
            .limit(limit)
        )
        evidence = [
            BehavioralEvidence(
                id=row.id,
                owner_id=row.user_id,
                source="discovery",
                event_type=row.event_type,
                meaning="observation",
                observed_at=row.client_occurred_at,
                recorded_at=row.received_at,
                target_type=row.target_type,
                target_id=row.target_id,
                target_status=(
                    "unverified" if row.target_type == "complete_look"
                    else "resolved" if row.product_id is not None
                    else "unavailable"
                ),
                surface=row.surface,
                product_id=row.product_id,
                current_product_category=category,
                current_product_subcategory=subcategory,
                current_product_available=available,
                current_product_color_id=_canonical_id(color, "preferredColors"),
                current_product_material_id=_canonical_id(material, "preferredMaterials"),
            )
            for row, category, subcategory, available, color, material in discovery
        ]
        feedback = self._session.execute(
            select(FeedbackEvents, SavedLooks.id)
            .outerjoin(SavedLooks, and_(
                SavedLooks.id == FeedbackEvents.target_saved_look_id,
                SavedLooks.user_id == owner_id,
            ))
            .options(load_only(
                FeedbackEvents.id,
                FeedbackEvents.user_id,
                FeedbackEvents.target_look_id,
                FeedbackEvents.occurred_at,
                FeedbackEvents.rating,
                raiseload=True,
            ))
            .where(FeedbackEvents.user_id == owner_id)
            .order_by(FeedbackEvents.occurred_at.desc(), FeedbackEvents.id.desc())
            .limit(limit)
        )
        for row, owned_saved_look_id in feedback:
            if owned_saved_look_id is not None:
                target_type, target_id = "saved_look", str(owned_saved_look_id)
            elif row.target_look_id is not None:
                target_type, target_id = "catalog_look", row.target_look_id
            else:
                target_type, target_id = None, None
            evidence.append(BehavioralEvidence(
                id=row.id,
                owner_id=row.user_id,
                source="feedback",
                event_type="recommendation_feedback",
                meaning="explicit_feedback",
                observed_at=row.occurred_at,
                target_type=target_type,
                target_id=target_id,
                target_status="resolved" if target_id is not None else "unknown",
                rating=row.rating,
            ))

        saved_looks = self._session.scalars(
            select(SavedLooks)
            .options(load_only(
                SavedLooks.id,
                SavedLooks.user_id,
                SavedLooks.look_id,
                SavedLooks.source_context,
                SavedLooks.created_at,
                raiseload=True,
            ))
            .where(SavedLooks.user_id == owner_id)
            .order_by(SavedLooks.created_at.desc(), SavedLooks.id.desc())
            .limit(limit)
        )
        evidence.extend(
            BehavioralEvidence(
                id=row.id,
                owner_id=row.user_id,
                source="saved_look",
                event_type="look_saved",
                meaning="observation",
                observed_at=row.created_at,
                target_type="saved_look",
                target_id=str(row.id),
                target_status="resolved",
                catalog_look_id=row.look_id,
                surface=row.source_context,
            )
            for row in saved_looks
        )
        evidence.sort(key=lambda item: (item.observed_at, item.id, item.source), reverse=True)
        return evidence[:limit]

    def purge_expired_behavioral_evidence(
        self,
        *,
        owner_id: UUID,
        now: datetime,
        duration_days: int = BEHAVIORAL_EVIDENCE_RETENTION_DAYS,
    ) -> dict[str, int]:
        """Delete expired behavioral learning records (POL-05, rolling 90 days).

        Never deletes ``SavedLooks``, ``WardrobeItems``, or explicit preferences.
        """
        if not isinstance(owner_id, UUID):
            raise ValueError("An authenticated owner UUID is required.")
        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("now must be timezone-aware")
        if duration_days <= 0:
            raise ValueError("duration_days must be positive")
        cutoff = now.astimezone(timezone.utc) - timedelta(days=duration_days)
        discovery_res = self._session.execute(
            delete(DiscoveryEvent).where(
                DiscoveryEvent.user_id == owner_id,
                DiscoveryEvent.guest_session_id.is_(None),
                DiscoveryEvent.client_occurred_at <= cutoff,
            )
        )
        feedback_res = self._session.execute(
            delete(FeedbackEvents).where(
                FeedbackEvents.user_id == owner_id,
                FeedbackEvents.occurred_at <= cutoff,
            )
        )
        signals_res = self._session.execute(
            delete(LearningSignals).where(
                LearningSignals.user_id == owner_id,
                LearningSignals.occurred_at <= cutoff,
            )
        )
        return {
            "discovery_events": int(getattr(discovery_res, "rowcount", 0) or 0),
            "feedback_events": int(getattr(feedback_res, "rowcount", 0) or 0),
            "learning_signals": int(getattr(signals_res, "rowcount", 0) or 0),
        }

    def erase_behavioral_evidence(
        self,
        *,
        owner_id: UUID,
        now: datetime | None = None,
    ) -> dict[str, int]:
        """Permanently erase owner-scoped behavioral evidence (POL-04/POL-20).

        Deletes discovery events, feedback events, and learning signals while
        advancing the learning cutoff so shared ``SavedLooks`` and delayed
        offline events cannot re-enter learning. Preserves ``SavedLooks`` and
        ``explicit_style_preferences``.
        """
        if not isinstance(owner_id, UUID):
            raise ValueError("An authenticated owner UUID is required.")
        stamp = (now or datetime.now(timezone.utc))
        if stamp.tzinfo is None or stamp.utcoffset() is None:
            raise ValueError("now must be timezone-aware")
        stamp = stamp.astimezone(timezone.utc)

        discovery_res = self._session.execute(
            delete(DiscoveryEvent).where(
                DiscoveryEvent.user_id == owner_id,
                DiscoveryEvent.guest_session_id.is_(None),
            )
        )
        feedback_res = self._session.execute(
            delete(FeedbackEvents).where(FeedbackEvents.user_id == owner_id)
        )
        signals_res = self._session.execute(
            delete(LearningSignals).where(LearningSignals.user_id == owner_id)
        )
        prefs = self._session.scalar(
            select(UserState.preferences).where(UserState.user_id == owner_id).with_for_update()
        )
        if prefs is not None:
            current = LearningControls.from_preferences(prefs)
            cutoff = max(current.cutoff, stamp) if current.cutoff is not None else stamp
            updated_control = LearningControls(current.enabled, cutoff).to_storage()
            self._session.execute(
                update(UserState)
                .where(UserState.user_id == owner_id)
                .values(
                    preferences=func.coalesce(UserState.preferences, cast({}, JSONB)).op("||")(
                        cast({LEARNING_KEY: updated_control}, JSONB)
                    ),
                    version=UserState.version + 1,
                    updated_at=func.now(),
                )
            )
        return {
            "discovery_events": int(getattr(discovery_res, "rowcount", 0) or 0),
            "feedback_events": int(getattr(feedback_res, "rowcount", 0) or 0),
            "learning_signals": int(getattr(signals_res, "rowcount", 0) or 0),
        }
