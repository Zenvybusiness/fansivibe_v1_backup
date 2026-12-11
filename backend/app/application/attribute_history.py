"""Owner-scoped attribute history read and lifecycle readiness (POL-01–POL-05).

This application service is NOT mounted as a public HTTP endpoint while
FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED=false and EXT-04/05/09 remain gated.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol
from uuid import UUID

from app.config.settings import get_settings
from app.domain.attribute_history import (
    ACCEPTED_HISTORY_RETENTION_DAYS,
    AttributeChangeClassification,
    AttributeHistoryRecord,
    AttributeHistoryView,
    classify_history_view,
    query_owner_history,
)
from app.domain.ports.repositories import UserProfileRecord
from app.domain.style_scalars import STYLE_PROFILE_DB_KEYS


class AttributeHistoryStore(Protocol):
    def list_for_owner(
        self,
        *,
        user_id: UUID,
        attribute_key: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[AttributeHistoryRecord]: ...

    def purge_expired_history(
        self,
        *,
        user_id: UUID,
        now: datetime,
        duration_days: int = ACCEPTED_HISTORY_RETENTION_DAYS,
    ) -> int: ...

    def erase_attribute_history(
        self,
        *,
        user_id: UUID,
        attribute_key: str,
        mode: Literal["history_only", "full_attribute"] = "history_only",
    ) -> int: ...


class OwnerProfileReader(Protocol):
    def get_profile(self, *, user_id: UUID) -> UserProfileRecord | None: ...


@dataclass(frozen=True)
class ClassifiedHistoryEntry:
    view: AttributeHistoryView
    classification: AttributeChangeClassification


class ReadAttributeHistory:
    """Owner-scoped, allowlisted scalar attribute history reader (POL-01, POL-03)."""

    def __init__(
        self,
        *,
        history: AttributeHistoryStore,
        profiles: OwnerProfileReader,
    ) -> None:
        self._history = history
        self._profiles = profiles

    def __call__(
        self,
        *,
        user_id: UUID,
        attribute_key: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ClassifiedHistoryEntry]:
        if not get_settings().attribute_history_enabled:
            return []
        if attribute_key is not None and attribute_key not in STYLE_PROFILE_DB_KEYS:
            raise ValueError("unsupported scalar attribute")
        if not 1 <= limit <= 100:
            raise ValueError("history limit must be between 1 and 100")
        if offset < 0:
            raise ValueError("history offset must be nonnegative")

        profile = self._profiles.get_profile(user_id=user_id)
        if profile is None:
            return []

        style = profile.style_profile or {}
        cleared_keys = {key for key in STYLE_PROFILE_DB_KEYS if key not in style}
        # Fetch bounded owner records so clear-boundary filtering has full context.
        raw_records = self._history.list_for_owner(
            user_id=user_id,
            attribute_key=attribute_key,
            limit=100,
            offset=0,
        )
        views = query_owner_history(
            raw_records,
            user_id=user_id,
            attribute_key=attribute_key,
            limit=limit,
            offset=offset,
            cleared_attribute_keys=cleared_keys,
        )
        return [
            ClassifiedHistoryEntry(view=view, classification=classify_history_view(view))
            for view in views
        ]
