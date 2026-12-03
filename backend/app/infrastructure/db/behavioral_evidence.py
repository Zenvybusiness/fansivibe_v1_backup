"""Internal evidence read over the existing ledgers and current saved looks."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.orm import Session, load_only

from app.domain.behavioral_evidence import BehavioralEvidence
from app.domain.preference_suggestions import MAX_TRANSITIONS, FavoriteTransition
from app.domain.style_preferences import catalog
from app.infrastructure.db.models import DiscoveryEvent, FeedbackEvents, Product, SavedLooks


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
