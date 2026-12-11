"""WP-U5b regression tests for Module 2 governance (POL-01–POL-05, POL-20) and beard-clear history."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.application.attribute_history import ReadAttributeHistory
from app.application.hair_beard_review import apply_hair_beard_review
from app.application.users import UpdatePreferences
from app.config.settings import get_settings
from app.domain.attribute_history import (
    ACCEPTED_HISTORY_RETENTION_DAYS,
    BEHAVIORAL_EVIDENCE_RETENTION_DAYS,
    DIAGNOSTIC_RETENTION_MAX_DAYS,
    AttributeChangeClassification,
    AttributeEventKind,
    AttributeHistoryEvidence,
    AttributeHistoryOperation,
    AttributeHistoryRecord,
    AttributeHistoryView,
    AttributeOutcome,
    accepted_history_retention_eligible,
    behavioral_evidence_retention_eligible,
    classify_history_view,
    diagnostic_retention_eligible,
)
from app.domain.hair_beard_observations import CONTRACT_VERSION, SOURCE
from app.domain.learning_controls import LearningControls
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
)
from app.infrastructure.db.repositories import (
    AnalysisRunRepositorySQL,
    AttributeHistoryRepositorySQL,
    UserStateRepositorySQL,
)
from tests.test_users_api import HEADERS, _seed_state, client


@pytest.fixture
def history_recording(monkeypatch):
    monkeypatch.setenv("FANSIVIBE_ENV", "test")
    monkeypatch.setenv("FANSIVIBE_ATTRIBUTE_HISTORY_ENABLED", "true")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _create_owner(session, *, style_profile: dict | None = None) -> tuple[object, object]:
    user = Users(auth_provider="dev", auth_subject=str(uuid4()), display_name="WP-U5b Owner")
    session.add(user)
    session.flush()
    session.add(UserState(user_id=user.id, style_profile=style_profile or {}))
    session.flush()
    return user.id, user


def test_read_attribute_history_disabled_by_default_and_classification_rules(db):
    assert get_settings().attribute_history_enabled is False
    with db() as session:
        owner_a, _ = _create_owner(session, style_profile={"face_shape": "heart"})
        session.commit()
        reader = ReadAttributeHistory(
            history=AttributeHistoryRepositorySQL(session),
            profiles=UserStateRepositorySQL(session),
        )
        assert reader(user_id=owner_a) == []

    base_view = dict(
        id=uuid4(),
        attribute_key="face_shape",
        outcome=AttributeOutcome.ACCEPTED,
        candidate_value="heart",
        accepted_value="heart",
        profile_version_before=1,
        profile_version_after=2,
        recorded_at=datetime(2026, 12, 1, tzinfo=timezone.utc),
    )
    assert (
        classify_history_view(
            AttributeHistoryView(**{**base_view, "event_kind": AttributeEventKind.OBSERVATION, "previous_value": None})
        )
        == AttributeChangeClassification.INITIAL_ACCEPTED
    )
    assert (
        classify_history_view(
            AttributeHistoryView(**{**base_view, "event_kind": AttributeEventKind.CORRECTION, "previous_value": "oval"})
        )
        == AttributeChangeClassification.CORRECTION
    )
    assert (
        classify_history_view(
            AttributeHistoryView(**{**base_view, "event_kind": AttributeEventKind.CONFIRMATION, "previous_value": "heart"})
        )
        == AttributeChangeClassification.CONFIRMATION
    )
    assert (
        classify_history_view(
            AttributeHistoryView(**{**base_view, "event_kind": AttributeEventKind.SUBMISSION, "previous_value": "oval"})
        )
        == AttributeChangeClassification.EXPLICIT_DECLARATION
    )
    assert (
        classify_history_view(
            AttributeHistoryView(**{**base_view, "event_kind": AttributeEventKind.OBSERVATION, "previous_value": "oval"})
        )
        == AttributeChangeClassification.PHYSICAL_CHANGE
    )


def test_post_clear_reestablishment_withholds_pre_clear_history(db, history_recording):
    with db() as session:
        owner_a, _ = _create_owner(session)
        session.commit()
        repo = UserStateRepositorySQL(session)
        history_repo = AttributeHistoryRepositorySQL(session)

        UpdatePreferences(user_state=repo)(user_id=owner_a, style_profile={"face_shape": "oval"})
        UpdatePreferences(user_state=repo)(user_id=owner_a, style_profile={"face_shape": None})
        UpdatePreferences(user_state=repo)(user_id=owner_a, style_profile={"face_shape": "heart"})

        entries = ReadAttributeHistory(history=history_repo, profiles=repo)(user_id=owner_a)
        assert len(entries) == 1
        assert entries[0].view.accepted_value == "heart"
        assert entries[0].view.previous_value is None
        assert entries[0].classification == AttributeChangeClassification.INITIAL_ACCEPTED


def test_beard_clear_review_records_scalar_history_without_unsupported_fields(db, history_recording):
    with db() as session:
        owner_a, _ = _create_owner(
            session,
            style_profile={"beard_present": True, "beard_density": "medium"},
        )
        now = datetime.now(timezone.utc)
        run = AnalysisRuns(
            user_id=owner_a,
            run_type="hairstyle",
            status="completed",
            engine_version="test",
            result={},
        )
        session.add(run)
        session.flush()
        run.result = {
            "hairBeardObservations": {
                "hairType": {
                    "value": "wavy",
                    "source": SOURCE,
                    "source_run_id": str(run.id),
                    "algorithm_version": CONTRACT_VERSION,
                    "model_version": "qwen2.5vl:3b",
                    "status": "estimated",
                    "analysis_timestamp": now.isoformat(),
                },
                "beardPresent": {
                    "value": False,
                    "source": SOURCE,
                    "source_run_id": str(run.id),
                    "algorithm_version": CONTRACT_VERSION,
                    "model_version": "qwen2.5vl:3b",
                    "status": "estimated",
                    "analysis_timestamp": now.isoformat(),
                },
            }
        }
        session.commit()

        state_repo = UserStateRepositorySQL(session)
        run_repo = AnalysisRunRepositorySQL(session)
        history_repo = AttributeHistoryRepositorySQL(session)

        updated = apply_hair_beard_review(
            runs=run_repo,
            user_state=state_repo,
            user_id=owner_a,
            run_id=run.id,
            selections={"hairType": None, "beardPresent": None},
            expected_version=0,
            confirm_beard_clear=True,
        )
        assert updated.style_profile["hair_type"] == "wavy"
        assert updated.style_profile["beard_present"] is False
        assert "beard_density" not in updated.style_profile

        rows = history_repo.list_for_owner(user_id=owner_a)
        assert [r.attribute_key for r in rows] == ["hair_type"]
        assert rows[0].event_kind == AttributeEventKind.OBSERVATION
        assert rows[0].accepted_value == "wavy"
        assert rows[0].evidence is not None
        assert rows[0].evidence.source == SOURCE


def test_retention_boundaries_and_purges_preserve_user_content(db, history_recording):
    now = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)
    rec_365 = AttributeHistoryRecord(
        id=uuid4(),
        user_id=uuid4(),
        attribute_key="face_shape",
        event_kind=AttributeEventKind.SUBMISSION,
        outcome=AttributeOutcome.ACCEPTED,
        previous_value=None,
        candidate_value="oval",
        accepted_value="oval",
        profile_version_before=0,
        profile_version_after=1,
        operation_key=uuid4(),
        event_ordinal=0,
        recorded_at=now - timedelta(days=ACCEPTED_HISTORY_RETENTION_DAYS),
    )
    rec_364 = rec_365.model_copy(update={"recorded_at": now - timedelta(days=364, hours=23)})
    assert accepted_history_retention_eligible(rec_365, now=now) is True
    assert accepted_history_retention_eligible(rec_364, now=now) is False

    assert behavioral_evidence_retention_eligible(now - timedelta(days=BEHAVIORAL_EVIDENCE_RETENTION_DAYS), now=now) is True
    assert behavioral_evidence_retention_eligible(now - timedelta(days=89, hours=23), now=now) is False
    assert diagnostic_retention_eligible(now - timedelta(days=DIAGNOSTIC_RETENTION_MAX_DAYS), now=now) is True
    assert diagnostic_retention_eligible(now - timedelta(days=29, hours=23), now=now) is False
    with pytest.raises(ValueError):
        diagnostic_retention_eligible(now, now=now, max_days=31)

    with db() as session:
        owner_a, _ = _create_owner(session, style_profile={"face_shape": "oval"})
        owner_b, _ = _create_owner(session, style_profile={"face_shape": "square"})
        session.add(
            SavedLooks(
                user_id=owner_a,
                title="Saved Look",
                source_context="outfit",
                snapshot={"selectedItemIds": []},
                idempotency_key=f"look-{uuid4()}",
            )
        )
        old_row = UserAttributeHistory(
            user_id=owner_a,
            attribute_key="face_shape",
            event_kind="submission",
            outcome="accepted",
            previous_value=None,
            candidate_value="oval",
            accepted_value="oval",
            profile_version_before=0,
            profile_version_after=1,
            operation_key=uuid4(),
            event_ordinal=0,
            recorded_at=now - timedelta(days=366),
        )
        fresh_row = UserAttributeHistory(
            user_id=owner_a,
            attribute_key="face_shape",
            event_kind="confirmation",
            outcome="accepted",
            previous_value="oval",
            candidate_value="oval",
            accepted_value="oval",
            profile_version_before=1,
            profile_version_after=2,
            operation_key=uuid4(),
            event_ordinal=0,
            recorded_at=now - timedelta(days=10),
        )
        other_old_row = UserAttributeHistory(
            user_id=owner_b,
            attribute_key="face_shape",
            event_kind="submission",
            outcome="accepted",
            previous_value=None,
            candidate_value="square",
            accepted_value="square",
            profile_version_before=0,
            profile_version_after=1,
            operation_key=uuid4(),
            event_ordinal=0,
            recorded_at=now - timedelta(days=400),
        )
        session.add_all([old_row, fresh_row, other_old_row])

        pid = uuid4()
        session.add(
            Product(
                id=pid,
                title="Retention Coat",
                category="outerwear",
                availability=True,
                attributes={"color": "navy"},
                price=100,
                currency="USD",
            )
        )
        session.flush()
        session.add(
            DiscoveryEvent(
                user_id=owner_a,
                event_type="product_save",
                target_type="product",
                target_id=str(pid),
                product_id=pid,
                surface="for_you_hero",
                client_event_id=uuid4(),
                payload_hash="h-old",
                client_occurred_at=now - timedelta(days=91),
                received_at=now - timedelta(days=91),
            )
        )
        session.add(
            FeedbackEvents(
                user_id=owner_a,
                target_look_id=None,
                rating="like",
                idempotency_key=f"fb-{uuid4()}",
                occurred_at=now - timedelta(days=95),
            )
        )
        session.add(
            LearningSignals(
                user_id=owner_a,
                signal_type="look_saved",
                label="Saved Look",
                context={"source": "outfit"},
                occurred_at=now - timedelta(days=95),
            )
        )
        session.commit()

        history_repo = AttributeHistoryRepositorySQL(session)
        purged_hist = history_repo.purge_expired_history(user_id=owner_a, now=now)
        purged_beh = BehavioralEvidenceReader(session).purge_expired_behavioral_evidence(owner_id=owner_a, now=now)
        session.commit()

        assert purged_hist == 1
        assert purged_beh == {"discovery_events": 1, "feedback_events": 1, "learning_signals": 1}
        assert len(history_repo.list_for_owner(user_id=owner_a)) == 1
        assert len(history_repo.list_for_owner(user_id=owner_b)) == 1
        assert UserStateRepositorySQL(session).get_profile(user_id=owner_a).style_profile["face_shape"] == "oval"
        assert len(session.execute(select(SavedLooks).where(SavedLooks.user_id == owner_a)).scalars().all()) == 1


def test_permanent_erasure_modes_and_behavioral_erasure(db, history_recording):
    with db() as session:
        owner_a, _ = _create_owner(session, style_profile={"face_shape": "oval", "skin_tone": "w02"})
        owner_b, _ = _create_owner(session, style_profile={"face_shape": "square"})
        session.commit()
        repo = UserStateRepositorySQL(session)
        history_repo = AttributeHistoryRepositorySQL(session)

        UpdatePreferences(user_state=repo)(user_id=owner_a, style_profile={"face_shape": "heart", "skin_tone": "w03"})
        UpdatePreferences(user_state=repo)(user_id=owner_b, style_profile={"face_shape": "round"})

        # 1. history_only erases face_shape history without deleting current UserState or skin_tone
        deleted_hist = history_repo.erase_attribute_history(
            user_id=owner_a, attribute_key="face_shape", mode="history_only"
        )
        session.commit()
        assert deleted_hist >= 1
        assert history_repo.list_for_attribute(user_id=owner_a, attribute_key="face_shape") == []
        assert len(history_repo.list_for_attribute(user_id=owner_a, attribute_key="skin_tone")) == 1
        assert repo.get_profile(user_id=owner_a).style_profile["face_shape"] == "heart"
        # Retry is idempotent
        assert history_repo.erase_attribute_history(user_id=owner_a, attribute_key="face_shape", mode="history_only") == 0

        # 2. full_attribute removes current scalar + provenance and bumps version
        v_before = repo.get_profile(user_id=owner_a).version
        history_repo.erase_attribute_history(
            user_id=owner_a, attribute_key="skin_tone", mode="full_attribute"
        )
        session.commit()
        after = repo.get_profile(user_id=owner_a)
        assert "skin_tone" not in after.style_profile
        assert "_provenance_skin_tone" not in after.style_profile
        assert after.version == v_before + 1
        assert after.style_profile["face_shape"] == "heart"
        assert len(history_repo.list_for_owner(user_id=owner_b)) == 1


def test_e7b_provenance_and_behavioral_erasure_preserve_explicit_preferences(db):
    owner = _seed_state(db)
    now = datetime.now(timezone.utc)
    with db() as session:
        for i in range(3):
            pid = uuid4()
            session.add(
                Product(
                    id=pid,
                    title=f"WP-U5b Navy {i}",
                    category="outerwear",
                    availability=True,
                    attributes={"color": "navy"},
                    price=100,
                    currency="USD",
                )
            )
            session.flush()
            session.add(
                DiscoveryEvent(
                    user_id=owner,
                    event_type="product_save",
                    target_type="product",
                    target_id=str(pid),
                    product_id=pid,
                    surface="for_you_hero",
                    client_event_id=uuid4(),
                    payload_hash=f"u5b-{i}",
                    client_occurred_at=now - timedelta(days=1),
                    received_at=now - timedelta(days=1),
                )
            )
        session.commit()

    sugg = client.get("/v1/users/me/preference-suggestions", headers=HEADERS).json()
    navy = next(s for s in sugg["suggestions"] if s["value"] == "navy")
    accept = client.post(
        f"/v1/users/me/preference-suggestions/{navy['id']}/review",
        headers=HEADERS,
        json={"action": "accept", "expectedVersion": sugg["profileVersion"]},
    )
    assert accept.status_code == 200
    v = accept.json()["version"]

    # Manual PATCH adds direct_declaration while preserving accepted_suggestion on navy
    patch = client.patch(
        "/v1/users/me",
        headers=HEADERS,
        json={
            "expectedVersion": v,
            "stylePreferences": {"preferredColors": ["navy", "black"]},
        },
    )
    assert patch.status_code == 200

    with db() as session:
        profile = UserStateRepositorySQL(session).get_profile(user_id=owner)
        prov = profile.preferences[PROVENANCE_KEY]["preferredColors"]
        assert prov["navy"]["source"] == "accepted_suggestion"
        assert prov["navy"]["suggestion_id"] == str(candidate_id(owner, "preferredColors", "navy"))
        assert prov["black"]["source"] == "direct_declaration"

        # Behavioral erasure deletes events & advances cutoff, but preserves explicit preferences & provenance
        erased = BehavioralEvidenceReader(session).erase_behavioral_evidence(owner_id=owner, now=now)
        session.commit()
        assert erased["discovery_events"] == 3
        after = UserStateRepositorySQL(session).get_profile(user_id=owner)
        assert after.preferences["explicit_style_preferences"]["preferredColors"] == ["black", "navy"]
        assert after.preferences[PROVENANCE_KEY]["preferredColors"]["navy"]["source"] == "accepted_suggestion"
        controls = LearningControls.from_preferences(after.preferences)
        assert controls.cutoff is not None
        assert controls.allows(now - timedelta(seconds=1), now + timedelta(seconds=5)) is False
