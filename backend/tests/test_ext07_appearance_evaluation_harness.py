"""EXT-07 Appearance Evaluation Harness & Contract Readiness Tests (WP-M3-1)."""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

from app.ai.mediapipe_face_adapter import MediaPipeFaceLandmarkerAdapter
from app.ai.vision_appearance_adapter import (
    AppearanceAnalysisError,
    OllamaVisionAppearanceAdapter,
)
from app.domain.hair_beard_observations import HairBeardObservations
from app.domain.services.appearance_extraction_eval import (
    AppearanceFixtureEntry,
    AppearanceFixtureManifest,
    AppearanceRunResult,
    ExpectedAttribute,
    ManifestValidationError,
    ModelRuntimeConfig,
    ObservedAttribute,
    PROPOSED_THRESHOLDS,
    classify_observation,
    evaluate_appearance_runs,
)
from app.domain.skin_body_observations import SkinBodyObservations, approved_reference


def test_pure_domain_ast_boundary():
    """appearance_extraction_eval.py must remain pure Python (BA-3)."""
    path = Path(__file__).resolve().parents[1] / "app" / "domain" / "services" / "appearance_extraction_eval.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    forbidden = {"fastapi", "sqlalchemy", "httpx", "requests", "os", "pathlib", "subprocess"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                assert root not in forbidden, f"Forbidden import: {alias.name}"
        elif isinstance(node, ast.ImportFrom) and node.module:
            root = node.module.split(".")[0]
            assert root not in forbidden, f"Forbidden import: {node.module}"
            assert not node.module.startswith("app.application")
            assert not node.module.startswith("app.infrastructure")


def test_manifest_rejects_unconsented_human_and_split_leakage():
    with pytest.raises(ManifestValidationError, match="consented_authorized"):
        AppearanceFixtureEntry(
            fixture_id="H01",
            asset_sha256="abc123",
            fixture_category="representative_human",
            evaluation_split="held_out",
            consent_status="pending_authorization",
            source_rights="none",
            capture_type="face_frontal",
            supported_domains=("face",),
            expected_attributes=(),
        )

    f1 = AppearanceFixtureEntry(
        fixture_id="H01",
        asset_sha256="abc123",
        fixture_category="representative_human",
        evaluation_split="calibration",
        consent_status="consented_authorized",
        source_rights="consent-001",
        capture_type="face_frontal",
        supported_domains=("face",),
        subject_pseudonym="subj-42",
        expected_attributes=(),
    )
    f2 = AppearanceFixtureEntry(
        fixture_id="H02",
        asset_sha256="def456",
        fixture_category="representative_human",
        evaluation_split="held_out",
        consent_status="consented_authorized",
        source_rights="consent-001",
        capture_type="face_angled",
        supported_domains=("face",),
        subject_pseudonym="subj-42",
        expected_attributes=(),
    )
    with pytest.raises(ManifestValidationError, match="Subject leakage"):
        AppearanceFixtureManifest(
            manifest_version="1.0",
            created_at="2026-12-11T00:00:00Z",
            fixtures=(f1, f2),
        )


def test_outcome_classification_distinguishes_omission_abstention_and_errors():
    assessable = ExpectedAttribute(
        attribute="faceShape", domain="face", assessable=True, expected_value="oval"
    )
    unassessable = ExpectedAttribute(
        attribute="beardPresent",
        domain="beard",
        assessable=False,
        abstention_reason="lower_face_occluded",
    )
    ambiguous = ExpectedAttribute(
        attribute="faceShape",
        domain="face",
        assessable=True,
        ground_truth_status="ambiguous",
    )

    assert classify_observation(assessable, None) == "missing_prediction"
    assert (
        classify_observation(
            assessable,
            ObservedAttribute(
                attribute="faceShape", domain="face", emitted=True, predicted_value="oval", confidence=0.8
            ),
        )
        == "correct_prediction"
    )
    assert (
        classify_observation(
            assessable,
            ObservedAttribute(
                attribute="faceShape", domain="face", emitted=True, predicted_value="round", confidence=0.9
            ),
        )
        == "incorrect_confident_prediction"
    )
    assert classify_observation(unassessable, None) == "correct_abstention"
    assert (
        classify_observation(
            unassessable,
            ObservedAttribute(
                attribute="beardPresent", domain="beard", emitted=True, predicted_value=False, confidence=0.85
            ),
        )
        == "incorrect_confident_prediction"
    )
    assert (
        classify_observation(
            ambiguous,
            ObservedAttribute(
                attribute="faceShape", domain="face", emitted=True, predicted_value="oval"
            ),
        )
        == "missing_reference"
    )
    assert (
        classify_observation(
            assessable,
            ObservedAttribute(
                attribute="faceShape",
                domain="face",
                emitted=False,
                failure_kind="model_unavailable",
            ),
        )
        == "model_unavailable"
    )


def test_v3b_reconciliation_metrics_and_no_path_leakage():
    """Reproduce V3B synthetic 6-fixture / 18-run counts in the governed harness."""
    f01 = AppearanceFixtureEntry(
        fixture_id="F01",
        asset_sha256="0d4485a693c6bc17fc86776f60a385d68eda72c28887437309e54853f95234c0",
        fixture_category="synthetic_contract",
        evaluation_split="contract_only",
        consent_status="synthetic_generated",
        source_rights="v3b-synthetic-pillow",
        capture_type="face_frontal",
        supported_domains=("face", "beard", "skin"),
        expected_attributes=(
            ExpectedAttribute("faceShape", "face", True, expected_value="oval"),
            ExpectedAttribute("beardPresent", "beard", True, expected_value=False),
            ExpectedAttribute(
                "skinTone", "skin", False, abstention_reason="missing_skin_reference"
            ),
        ),
    )
    f02 = AppearanceFixtureEntry(
        fixture_id="F02",
        asset_sha256="ee9c1d5e0e09f801079b55d5c0827326f627093e9be5aaa517d2cd6373db1934",
        fixture_category="synthetic_contract",
        evaluation_split="contract_only",
        consent_status="synthetic_generated",
        source_rights="v3b-synthetic-pillow",
        capture_type="face_frontal",
        supported_domains=("beard", "skin"),
        expected_attributes=(
            ExpectedAttribute("beardPresent", "beard", True, expected_value=True),
            ExpectedAttribute(
                "skinTone", "skin", False, abstention_reason="missing_skin_reference"
            ),
        ),
    )
    b01 = AppearanceFixtureEntry(
        fixture_id="B01",
        asset_sha256="088a2f610b20abbadbf4b5849fcf08e447b915d1dc607628cc24abb51dcb4958",
        fixture_category="synthetic_contract",
        evaluation_split="contract_only",
        consent_status="synthetic_generated",
        source_rights="v3b-synthetic-pillow",
        capture_type="full_body",
        supported_domains=("body", "skin"),
        expected_attributes=(
            ExpectedAttribute("bodyShape", "body", True, expected_value="triangle"),
            ExpectedAttribute(
                "skinTone", "skin", False, abstention_reason="body_mode_excludes_skin"
            ),
        ),
    )
    manifest = AppearanceFixtureManifest(
        manifest_version="v3b-reconciled-1.0",
        created_at="2026-12-02T00:00:00Z",
        fixtures=(f01, f02, b01),
    )
    runs = []
    for idx in range(3):
        runs.append(
            AppearanceRunResult(
                fixture_id="F01",
                run_index=idx,
                observations=(
                    ObservedAttribute(
                        "faceShape", "face", True, predicted_value="oval", confidence=0.85
                    ),
                ),
                latency_ms=850.0,
            )
        )
        runs.append(
            AppearanceRunResult(
                fixture_id="F02",
                run_index=idx,
                observations=(),
                latency_ms=850.0,
            )
        )
        runs.append(
            AppearanceRunResult(
                fixture_id="B01",
                run_index=idx,
                observations=(),
                latency_ms=400.0,
            )
        )

    report = evaluate_appearance_runs(
        manifest,
        runs,
        ModelRuntimeConfig(
            adapter_id="ollama-vision-v1",
            model_name="qwen3-vl:4b-instruct",
            model_digest="ee4b975b58c17ce268cd19d40db35d5edc64603035d2ffc1fee1968eb0947f7b",
            quantization="Q4_K_M",
            mediapipe_model_version="face_landmarker_v2_0.10.21",
            skin_reference_configured=False,
            is_live_model=True,
        ),
    )
    serialized = json.dumps(report)
    assert "/tmp/" not in serialized
    assert "/home/" not in serialized

    face = report["domains"]["face"]
    assert face["metrics"]["supported_label_accuracy_over_emitted"] == 1.0
    assert face["metrics"]["assessable_coverage"] == 1.0
    assert face["metrics"]["repeatability_rate"] == 1.0

    beard = report["domains"]["beard"]
    assert beard["denominators"]["labeled_assessable_opportunities"] == 6
    assert beard["metrics"]["assessable_coverage"] == 0.0
    assert beard["metrics"]["failure_to_observe_rate"] == 1.0
    assert beard["metrics"]["supported_label_accuracy_over_emitted"] is None

    body = report["domains"]["body"]
    assert body["denominators"]["labeled_assessable_opportunities"] == 3
    assert body["metrics"]["assessable_coverage"] == 0.0

    skin = report["domains"]["skin"]
    assert skin["metrics"]["correct_abstention_rate"] == 1.0
    assert PROPOSED_THRESHOLDS["skin"].is_approved is False
    assert PROPOSED_THRESHOLDS["skin"].min_supported_accuracy is None


def test_skin_reference_and_suitability_fail_closed_contracts():
    assert approved_reference({}) == {}
    assert approved_reference({"invalid_code": "desc", "w02": "  "}) == {}

    adapter = OllamaVisionAppearanceAdapter(
        model="test-vision",
        skin_reference={},
        chat_fn=lambda **_: {
            "face_shape": "oval",
            "confidence": 0.8,
            "skin_body": {
                "skin_tone": {
                    "value": "w02",
                    "visibility": "clear",
                    "lighting": "usable",
                    "surface": "unobstructed",
                }
            },
        },
    )
    from uuid import uuid4

    profile = adapter.analyze(media_ref={}, user_id=uuid4(), image_bytes=b"fake-bytes")
    assert profile.skin_body_observations is None
    assert profile.skinTone == ""

    # Contradictory beardPresent=False with beard details is stripped
    from datetime import datetime, timezone

    hb = HairBeardObservations.parse(
        {
            "beard_present": {"value": False, "visibility": "clear"},
            "beard_density": {"value": "dense", "visibility": "clear"},
            "hair_type": {"value": "wavy", "visibility": "clear"},
        },
        source="ollama-vision-v1",
        model_version="test",
        analysis_timestamp=datetime.now(timezone.utc),
    )
    assert hb is not None
    assert dict(hb.values) == {"hairType": "wavy"}

    # Body observations require all suitability fields
    sb = SkinBodyObservations.parse(
        {
            "body_type": {
                "value": "slim",
                "visibility": "clear",
                "framing": "cropped",
                "silhouette": "clear",
                "pose": "neutral",
                "perspective": "undistorted",
            }
        },
        scope="full_body",
        skin_reference=None,
        source="ollama-vision-v1",
        model_version="test",
        analysis_timestamp=datetime.now(timezone.utc),
    )
    assert sb is None

    # MediaPipe fails closed on invalid image bytes and disabled state
    mp_disabled = MediaPipeFaceLandmarkerAdapter(enabled=False)
    with pytest.raises(AppearanceAnalysisError, match="analyzer_unavailable"):
        mp_disabled.extract_raw_measurements(image_bytes=b"123")

    mp_enabled = MediaPipeFaceLandmarkerAdapter(
        enabled=True, detect_fn=lambda _: None
    )
    with pytest.raises(AppearanceAnalysisError, match="invalid_image"):
        mp_enabled.extract_raw_measurements(image_bytes=b"not-an-image")
