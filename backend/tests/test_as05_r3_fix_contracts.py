"""Backend contract tests for AS05-R3-FIX (FIX-01 & FIX-05).

Verifies:
- FIX-01: `UpdatePreferences` accepts `low`, `medium`, `high` for
  `maintenancePreference` and rejects unmapped frontend labels (`minimal`,
  `moderate`) with a 422 VALIDATION_ERROR.
- FIX-05: `UpdatePreferences` enforces `expectedVersion` optimistic concurrency
  for style attributes, preference fields, and settings updates when
  `expected_version` is supplied.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID, uuid4

import pytest

from app.api.errors import ApiError
from app.api.schemas.users import UpdatePreferencesRequest
from app.application.users import UpdatePreferences


@dataclass
class _FakeUserStateRecord:
    user_id: UUID
    version: int = 1
    style_profile: dict = field(default_factory=dict)
    preferences: dict = field(default_factory=dict)
    settings: dict = field(default_factory=dict)
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class _VersionedFakeUserStateRepo:
    def __init__(self, record: _FakeUserStateRecord) -> None:
        self._record = record

    def get_profile(self, *, user_id: UUID) -> _FakeUserStateRecord | None:
        if user_id != self._record.user_id:
            return None
        return self._record

    def update_profile(
        self,
        *,
        user_id: UUID,
        style_profile: dict | None = None,
        preferences: dict | None = None,
        settings: dict | None = None,
        current_appearance: dict | None = None,
        expected_version: int | None = None,
        accepted_evidence: dict | None = None,
        review_confirmed_beard_clear: bool | None = None,
    ) -> bool:
        if user_id != self._record.user_id:
            return False
        if expected_version is not None and self._record.version != expected_version:
            raise ApiError(
                status_code=409,
                code="CONFLICT",
                message="stale_profile",
            )
        if style_profile:
            for k, v in style_profile.items():
                if v is None:
                    self._record.style_profile.pop(k, None)
                else:
                    self._record.style_profile[k] = v
        if current_appearance:
            for k, v in current_appearance.items():
                if v is None:
                    self._record.style_profile.pop(k, None)
                else:
                    self._record.style_profile[k] = v
        if preferences:
            for k, v in preferences.items():
                if v is None:
                    self._record.preferences.pop(k, None)
                else:
                    self._record.preferences[k] = v
        if settings:
            for k, v in settings.items():
                if v is None:
                    self._record.settings.pop(k, None)
                else:
                    self._record.settings[k] = v
        self._record.version += 1
        return True


def test_fix01_backend_maintenance_preference_contract() -> None:
    uid = uuid4()
    repo = _VersionedFakeUserStateRepo(_FakeUserStateRecord(user_id=uid, version=1))
    use_case = UpdatePreferences(user_state=repo)

    for backend_choice in ("low", "medium", "high"):
        req = UpdatePreferencesRequest(maintenancePreference=backend_choice)
        updated = use_case(
            user_id=uid,
            maintenance_preference=req.maintenancePreference,
        )
        assert updated.preferences["maintenance_preference"] == backend_choice

    for unmapped_frontend_label in ("minimal", "moderate"):
        req = UpdatePreferencesRequest(maintenancePreference=unmapped_frontend_label)
        with pytest.raises(ApiError) as exc_info:
            use_case(
                user_id=uid,
                maintenance_preference=req.maintenancePreference,
            )
        assert exc_info.value.status_code == 422
        assert exc_info.value.code == "VALIDATION_ERROR"


def test_fix05_expected_version_checked_across_style_pref_and_settings() -> None:
    uid = uuid4()
    repo = _VersionedFakeUserStateRepo(_FakeUserStateRecord(user_id=uid, version=1))
    use_case = UpdatePreferences(user_state=repo)

    # 1. Style update with matching expectedVersion=1 -> bumps to 2
    r1 = use_case(
        user_id=uid,
        style_profile={"hairType": "wavy"},
        expected_version=1,
    )
    assert r1.version == 2

    # 2. Preference update with stale expectedVersion=1 -> 409 CONFLICT
    with pytest.raises(ApiError) as exc_pref:
        use_case(
            user_id=uid,
            maintenance_preference="low",
            expected_version=1,
        )
    assert exc_pref.value.status_code == 409

    # 3. Preference update with current expectedVersion=2 -> bumps to 3
    r2 = use_case(
        user_id=uid,
        maintenance_preference="low",
        expected_version=2,
    )
    assert r2.version == 3

    # 4. Settings update with stale expectedVersion=2 -> 409 CONFLICT
    with pytest.raises(ApiError) as exc_settings:
        use_case(
            user_id=uid,
            settings={"hairPreferences": []},
            expected_version=2,
        )
    assert exc_settings.value.status_code == 409

    # 5. Settings update with current expectedVersion=3 -> bumps to 4
    r3 = use_case(
        user_id=uid,
        settings={"hairPreferences": []},
        expected_version=3,
    )
    assert r3.version == 4
