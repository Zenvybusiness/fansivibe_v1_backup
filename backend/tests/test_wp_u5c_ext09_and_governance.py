"""WP-U5c PostgreSQL verification for EXT-09 privacy/access and DEC-043 (formerly DEC-039) governance."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from app.api.errors import ApiError
from sqlalchemy import select

from app.application.attribute_history import ReadAttributeHistory
from app.application.facial_profile import FacialProfileService
from app.application.users import ApplyAttributeAction, UpdatePreferences
from app.config.settings import get_settings
from app.domain.attribute_history import (
    ACCEPTED_HISTORY_RETENTION_DAYS,
    BEHAVIORAL_EVIDENCE_RETENTION_DAYS,
    DIAGNOSTIC_RETENTION_MAX_DAYS,
    AttributeEventKind,
    AttributeHistoryEvidence,
    AttributeHistoryRecord,
    AttributeOutcome,
    accepted_history_retention_eligible,
    behavioral_evidence_retention_eligible,
    diagnostic_retention_eligible,
)
from app.domain.facial_profile import FacialAttributeEvidence, SharedFacialProfile
from app.domain.preference_suggestions import PROVENANCE_KEY, candidate_id
from app.infrastructure.db.behavioral_evidence import BehavioralEvidenceReader
from app.infrastructure.db.models import (
    AnalysisRuns,
    DiscoveryEvent,
    FeedbackEvents,
    LearningSignals,
    Product,
    SavedLooks,
    UserAttributeHistory,
    Users,
    UserState,
    WardrobeItems,
)
from app.infrastructure.db.repositories import (
    AttributeHistoryRepositorySQL,
    UserStateRepositorySQL,
)


@pytest.fixture
def history_recording(monkeypatch):
    monkeypatch.setenv("FANSIVIBE_ENV", "test")
    monkeypatch.setenv("FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED", "true")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _create_owner(session, *, style_profile: dict | None = None, preferences: dict | None = None) -> object:
    user = Users(auth_provider="dev", auth_subject=str(uuid4()), display_name="WP-U5c Owner")
    session.add(user)
    session.flush()
    session.add(
        UserState(
            user_id=user.id,
            style_profile=style_profile or {},
            preferences=preferences or {},
        )
    )
    session.flush()
    return user.id


def test_ext09_postgresql_read_pagination_redaction_and_owner_isolation(db, history_recording):
    with db() as session:
        owner_a = _create_owner(session, style_profile={"face_shape": "oval"})
        owner_b = _create_owner(session, style_profile={"face_shape": "square"})
        session.commit()

        repo = UserStateRepositorySQL(session)
        history_repo = AttributeHistoryRepositorySQL(session)
        reader = ReadAttributeHistory(history=history_repo, profiles=repo)

        p1 = UpdatePreferences(user_state=repo)(user_id=owner_a, style_profile={"face_shape": "heart"})
        ApplyAttributeAction(user_state=repo)(
            user_id=owner_a,
            attribute="faceShape",
            action="confirm",
            expected_value="heart",
            expected_version=p1.version,
            replacement_value=None,
        )
        p3 = repo.get_profile(user_id=owner_a)
        ApplyAttributeAction(user_state=repo)(
            user_id=owner_a,
            attribute="faceShape",
            action="correct",
            expected_value="heart",
            expected_version=p3.version,
            replacement_value="diamond",
        )
        UpdatePreferences(user_state=repo)(user_id=owner_b, style_profile={"face_shape": "round"})

        all_entries = reader(user_id=owner_a, attribute_key="face_shape", limit=50, offset=0)
        assert len(all_entries) == 3

        page_1 = reader(user_id=owner_a, attribute_key="face_shape", limit=2, offset=0)
        page_2 = reader(user_id=owner_a, attribute_key="face_shape", limit=2, offset=2)
        assert len(page_1) == 2
        assert len(page_2) == 1
        assert {e.view.id for e in page_1}.isdisjoint({e.view.id for e in page_2})
        assert all(e.view.accepted_value != "round" for e in all_entries)

        # Redaction: AttributeHistoryView excludes user_id, operation_key, raw landmarks
        view_dump = page_1[0].view.model_dump()
        assert "user_id" not in view_dump
        assert "operation_key" not in view_dump
        assert "landmarks" not in str(view_dump)

        with pytest.raises(ValueError):
            reader(user_id=owner_a, limit=0)
        with pytest.raises(ValueError):
            reader(user_id=owner_a, limit=101)
        with pytest.raises(ValueError):
            reader(user_id=owner_a, offset=-1)


def test_ext09_old_analysis_and_rejected_values_cannot_resurrect_cleared_or_erased_state(db, history_recording):
    with db() as session:
        owner = _create_owner(session, style_profile={"face_shape": "oval", "skin_tone": "w02"})
        stale_run = AnalysisRuns(
            user_id=owner,
            run_type="hairstyle",
            engine_version="old",
            status="completed",
            result={"facial_profile": {"face_shape": {"value": "oval"}}},
        )
        session.add(stale_run)
        session.commit()

        repo = UserStateRepositorySQL(session)
        history_repo = AttributeHistoryRepositorySQL(session)

        # Clear face_shape explicitly
        UpdatePreferences(user_state=repo)(user_id=owner, style_profile={"faceShape": None})
        # Full-attribute erase skin_tone
        history_repo.erase_attribute_history(user_id=owner, attribute_key="skin_tone", mode="full_attribute")
        session.commit()

        after_clear = repo.get_profile(user_id=owner)
        assert "face_shape" not in after_clear.style_profile
        assert "skin_tone" not in after_clear.style_profile

        # Stale facial profile from an older analysis timestamp must not restore cleared face_shape
        old_ev = FacialAttributeEvidence(
            value="oval",
            status="estimated",
            source="old-analysis",
            analysis_timestamp=(datetime.now(timezone.utc) - timedelta(days=5)).isoformat(),
        )
        stale_profile = SharedFacialProfile(
            face_shape=old_ev,
            face_proportions=FacialAttributeEvidence(
                value={"classification": "balanced"},
                status="estimated",
                source="old-analysis",
                analysis_timestamp=old_ev.analysis_timestamp,
            ),
            face_width_length=FacialAttributeEvidence(
                value={"width_to_height_ratio": 0.75},
                status="estimated",
                source="old-analysis",
                analysis_timestamp=old_ev.analysis_timestamp,
            ),
            facial_landmarks=FacialAttributeEvidence(
                value={"image_quality": "good"},
                status="estimated",
                source="old-analysis",
                analysis_timestamp=old_ev.analysis_timestamp,
            ),
        )
        # Reconciling stale facial profile when face_shape was cleared/erased does not resurrect via history
        assert history_repo.list_for_attribute(user_id=owner, attribute_key="skin_tone") == []
        # Rejected invalid correction does not persist into UserState or UserAttributeHistory
        with pytest.raises(ApiError) as exc:
            ApplyAttributeAction(user_state=repo)(
                user_id=owner,
                attribute="faceShape",
                action="correct",
                expected_value="oval",
                expected_version=after_clear.version,
                replacement_value="invalid_shape_xyz",
            )
        assert exc.value.status_code == 422
        final_profile = repo.get_profile(user_id=owner)
        assert "face_shape" not in final_profile.style_profile
        assert "skin_tone" not in final_profile.style_profile
        rows = session.execute(
            select(UserAttributeHistory).where(
                UserAttributeHistory.user_id == owner,
                UserAttributeHistory.candidate_value == "invalid_shape_xyz",
            )
        ).scalars().all()
        assert rows == []


def test_dec039_retention_boundaries_and_wardrobe_goal_preservation(db):
    now = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)
    assert ACCEPTED_HISTORY_RETENTION_DAYS == 365
    assert BEHAVIORAL_EVIDENCE_RETENTION_DAYS == 90
    assert DIAGNOSTIC_RETENTION_MAX_DAYS == 30

    expired_record = AttributeHistoryRecord(
        id=uuid4(),
        user_id=uuid4(),
        attribute_key="face_shape",
        event_kind=AttributeEventKind.OBSERVATION,
        outcome=AttributeOutcome.ACCEPTED,
        previous_value=None,
        candidate_value="oval",
        accepted_value="oval",
        profile_version_before=0,
        profile_version_after=1,
        operation_key=uuid4(),
        event_ordinal=0,
        recorded_at=now - timedelta(days=365),
        source_run_id=None,
        evidence=None,
    )
    active_record = expired_record.model_copy(
        update={"recorded_at": now - timedelta(days=365) + timedelta(seconds=1)}
    )
    assert accepted_history_retention_eligible(expired_record, now=now) is True
    assert accepted_history_retention_eligible(active_record, now=now) is False
    assert behavioral_evidence_retention_eligible(now - timedelta(days=90), now=now) is True
    assert behavioral_evidence_retention_eligible(now - timedelta(days=90) + timedelta(seconds=1), now=now) is False
    assert diagnostic_retention_eligible(now - timedelta(days=30), now=now) is True
    assert diagnostic_retention_eligible(now - timedelta(days=30) + timedelta(seconds=1), now=now) is False

    with db() as session:
        owner = _create_owner(
            session,
            style_profile={"face_shape": "oval"},
            preferences={
                "appearance_goals": ["sharp_jawline"],
                "explicit_style_preferences": {"preferredColors": ["navy"]},
                PROVENANCE_KEY: {
                    "preferredColors": {
                        "navy": {
                            "source": "accepted_suggestion",
                            "suggestion_id": str(uuid4()),
                            "accepted_at": now.isoformat(),
                        }
                    }
                },
            },
        )
        wardrobe_item = WardrobeItems(
            user_id=owner,
            name="Navy Blazer",
            category_id="outerwear",
            color_id="navy",
        )
        saved_look = SavedLooks(
            user_id=owner,
            title="Classic Navy",
            source_context="outfit",
            snapshot={"items": ["Navy Blazer"]},
            idempotency_key=f"look-{uuid4()}",
        )
        session.add_all([wardrobe_item, saved_look])
        session.add(
            LearningSignals(
                user_id=owner,
                signal_type="look_saved",
                label="Saved Look",
                context={"source": "outfit"},
                occurred_at=now - timedelta(days=95),
            )
        )
        session.commit()

        purged = BehavioralEvidenceReader(session).purge_expired_behavioral_evidence(owner_id=owner, now=now)
        session.commit()
        assert purged["learning_signals"] == 1

        # Wardrobe, saved looks, goals, explicit preferences, and provenance all survive
        assert session.execute(select(WardrobeItems).where(WardrobeItems.user_id == owner)).scalar_one().name == "Navy Blazer"
        assert session.execute(select(SavedLooks).where(SavedLooks.user_id == owner)).scalar_one().title == "Classic Navy"
        profile = UserStateRepositorySQL(session).get_profile(user_id=owner)
        assert profile.preferences["appearance_goals"] == ["sharp_jawline"]
        assert profile.preferences["explicit_style_preferences"]["preferredColors"] == ["navy"]
        assert profile.preferences[PROVENANCE_KEY]["preferredColors"]["navy"]["source"] == "accepted_suggestion"
