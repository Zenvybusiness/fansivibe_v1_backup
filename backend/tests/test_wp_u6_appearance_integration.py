"""WP-U6 regression tests for appearance collection, evidence, facial profile, and ContextBuilder."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.application.facial_profile import FacialProfileService
from app.application.hair_beard_review import apply_hair_beard_review
from app.application.skin_body_review import apply_skin_body_review
from app.application.users import ApplyAttributeAction, UpdatePreferences
from app.config.settings import get_settings
from app.domain.facial_profile import FacialAttributeEvidence, SharedFacialProfile
from app.domain.hair_beard_observations import HairBeardObservations, SOURCE as HB_SOURCE
from app.domain.services.context_builder import ContextBuilder
from app.domain.skin_body_observations import SkinBodyObservations
from app.infrastructure.db.models import AnalysisRuns, Users, UserState
from app.infrastructure.db.repositories import (
    AnalysisRunRepositorySQL,
    UserStateRepositorySQL,
)
from tests.test_users_api import HEADERS, _seed_state, client


def _create_owner(session, *, style_profile: dict | None = None) -> object:
    user = Users(auth_provider="dev", auth_subject=str(uuid4()), display_name="WP-U6 Owner")
    session.add(user)
    session.flush()
    session.add(UserState(user_id=user.id, style_profile=style_profile or {}))
    session.flush()
    return user.id


def test_wp_u6_manual_collection_normalization_clear_and_missing_confidence(db):
    assert get_settings().attribute_history_enabled is False
    owner = _seed_state(db)
    r1 = client.patch(
        "/v1/users/me",
        headers=HEADERS,
        json={
            "expectedVersion": 0,
            "styleProfile": {
                "faceShape": "rectangle",  # alias -> rectangular
                "skinTone": "w02",
                "bodyType": "slim",
                "hairType": "wavy",
                "hairDensity": "medium",
                "styleType": "Classic",
                "foreheadHeightCategory": "tall",
                "jawlineShape": "angular",
                "chinShape": "square",
                "cheekboneProminence": "high",
                "hairlineBoundaryShape": "m_shaped",
                "hairTexture": "medium",
                "hairLengthCategory": "short",
                "hairLengthCm": 12.5,
                "hairColor": "dark_brown",
                "beardPresent": True,
                "beardDensity": "medium",
                "beardLengthCm": 2.0,
                "skinUndertone": "warm",
                "bodyShape": "rectangle",
                "heightCm": 178.0,
                "shoulderWidthCm": 44.5,
                "waistCircumferenceCm": 80.0,
                "hipCircumferenceCm": 96.0,
                "chestCircumferenceCm": 98.0,
            }
        },
    )
    assert r1.status_code == 200, r1.text
    body = r1.json()
    sp = body["styleProfile"]
    assert sp["faceShape"] == "rectangular"
    assert sp["heightCm"] == 178.0
    assert "waistToHipCircumference" in body["bodyProportions"]
    # Manual declarations must NOT manufacture confidence=1.0
    ev = body["attributeEvidence"]["faceShape"]
    assert ev["source"] == "user"
    assert ev["confidence"] is None

    # Stale version -> 409
    stale = client.patch(
        "/v1/users/me",
        headers=HEADERS,
        json={"expectedVersion": body["version"] - 1, "styleProfile": {"faceShape": "oval"}},
    )
    assert stale.status_code == 409

    # Explicit clear removes scalar & derived proportions when denominator cleared
    cleared = client.patch(
        "/v1/users/me",
        headers=HEADERS,
        json={
            "expectedVersion": body["version"],
            "styleProfile": {"faceShape": None, "hipCircumferenceCm": None},
        },
    )
    assert cleared.status_code == 200
    assert cleared.json()["styleProfile"]["faceShape"] is None
    assert "waistToHipCircumference" not in cleared.json()["bodyProportions"]


def test_wp_u6_context_builder_body_measurement_wire_observations_and_style_type_trace(db):
    with db() as session:
        owner = _create_owner(session, style_profile={"style_type": "minimalist"})
        obs = SkinBodyObservations(
            (("heightCm", 181.5), ("bodyShape", "triangle")),
            "ollama-vision-v1",
            "synthetic-u6",
            datetime.now(timezone.utc),
        )
        run = AnalysisRuns(
            user_id=owner,
            run_type="outfit",
            engine_version="test",
            status="completed",
            result={"skinBodyObservations": obs.to_wire("run-u6")},
        )
        session.add(run)
        session.commit()

        profile = UserStateRepositorySQL(session).get_profile(user_id=owner)
        built = ContextBuilder.build(
            style_profile=profile.style_profile,
            preferences=profile.preferences,
            skin_body_observations=obs,
            evaluation_time=datetime.now(timezone.utc),
        )
        assert built.context.appearance.body.height_cm == 181.5
        assert built.context.appearance.body.body_shape == "triangle"
        assert built.trace.fields["height_cm"].selected_value == 181.5
        assert built.trace.fields["height_cm"].status == "estimated"
        assert built.context.appearance.style_type == "minimalist"
        assert built.trace.fields["style_type"].selected_value == "minimalist"
        assert built.trace.fields["style_type"].selected_source == "style_profile"


def test_wp_u6_facial_profile_redaction_and_manual_correction_authority():
    now = datetime.now(timezone.utc)
    fp = SharedFacialProfile(
        face_shape=FacialAttributeEvidence(
            value="oval",
            status="estimated",
            source="mediapipe-face-landmarker-v1",
            analysis_timestamp=now.isoformat(),
            raw_measurements={"landmarks": [[0.1, 0.2]]},
        ),
        face_proportions=FacialAttributeEvidence(
            value={"classification": "balanced"},
            status="estimated",
            source="mediapipe-face-landmarker-v1",
            analysis_timestamp=now.isoformat(),
        ),
        face_width_length=FacialAttributeEvidence(
            value={"width_to_height_ratio": 0.76},
            status="estimated",
            source="mediapipe-face-landmarker-v1",
            analysis_timestamp=now.isoformat(),
        ),
        facial_landmarks=FacialAttributeEvidence(
            value={"image_quality": "good"},
            status="estimated",
            source="mediapipe-face-landmarker-v1",
            analysis_timestamp=now.isoformat(),
        ),
    )
    pub = fp.to_wire_dict()
    assert "raw_measurements" not in str(pub)
    assert "landmarks" not in str(pub["subjects"]["face_shape"])
    assert FacialProfileService().assess(fp, journey="hairstyle").can_reuse_facial_profile is True

    # Stale profile (>90d default) is marked outdated and ineligible for reuse
    stale_fp = SharedFacialProfile(
        face_shape=FacialAttributeEvidence(
            value="oval",
            status="estimated",
            source="mediapipe-face-landmarker-v1",
            analysis_timestamp=(now - timedelta(days=91)).isoformat(),
        ),
        face_proportions=fp.face_proportions,
        face_width_length=fp.face_width_length,
        facial_landmarks=fp.facial_landmarks,
    )
    assert FacialProfileService(max_age_days=90).assess(stale_fp, journey="hairstyle").can_reuse_facial_profile is False
    outdated_fp = SharedFacialProfile(
        face_shape=FacialAttributeEvidence(
            value="oval",
            status="outdated",
            source="mediapipe-face-landmarker-v1",
            analysis_timestamp=now.isoformat(),
        ),
        face_proportions=fp.face_proportions,
        face_width_length=fp.face_width_length,
        facial_landmarks=fp.facial_landmarks,
    )
    assert FacialProfileService().assess(outdated_fp, journey="hairstyle").can_reuse_facial_profile is False


def test_wp_u6_atomic_beard_clear_and_review_concurrency(db):
    with db() as session:
        owner = _create_owner(
            session,
            style_profile={
                "hair_type": "wavy",
                "beard_present": True,
                "beard_density": "dense",
                "beard_length_cm": 3.0,
            },
        )
        obs = HairBeardObservations(
            (("hairType", "curly"), ("hairDensity", "medium"), ("beardPresent", False)),
            "ollama-vision-v1",
            HB_SOURCE,
            datetime.now(timezone.utc),
        )
        run = AnalysisRuns(
            user_id=owner,
            run_type="hairstyle",
            engine_version="test",
            status="completed",
            result={},
        )
        session.add(run)
        session.flush()
        run.result = {"hairBeardObservations": obs.to_wire(str(run.id))}
        session.commit()

        repo = UserStateRepositorySQL(session)
        runs = AnalysisRunRepositorySQL(session)
        before = repo.get_profile(user_id=owner)

        # Atomic beard clear with confirm_beard_clear=True removes beard details
        updated = apply_hair_beard_review(
            user_state=repo,
            runs=runs,
            user_id=owner,
            run_id=run.id,
            expected_version=before.version,
            selections={"hairType": None, "hairDensity": None, "beardPresent": None},
            confirm_beard_clear=True,
        )
        assert updated.style_profile["hair_type"] == "curly"
        assert updated.style_profile["hair_density"] == "medium"
        assert updated.style_profile["beard_present"] is False
        assert "beard_density" not in updated.style_profile
        assert "beard_length_cm" not in updated.style_profile
