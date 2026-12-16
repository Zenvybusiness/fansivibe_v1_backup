"""Regression tests for Module 3 / WP-M3-3: Skin and Body Intelligence,
Observation Extraction, Reference Enforcement, Suitability Readiness,
Ambiguous-Subject Safety, and Carried-Forward M3-2 Regressions.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import io
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest

from app.ai.vision_appearance_adapter import (
    AppearanceAnalysisError,
    LEGACY_PROMPT_VERSION,
    OllamaVisionAppearanceAdapter,
    PRODUCTION_PROMPT_VERSION,
    PROMPT_VERSION as CLARIFIED_PROMPT_VERSION,
)
from app.application.analysis import (
    CreateBodyAppearanceRun,
    CreateHairstyleImageRun,
    CreateOutfitRun,
    EphemeralHairstyleAnalysis,
    EphemeralOutfitAnalysis,
)
from app.application.facial_profile import FacialProfileService
from app.application.hair_beard_review import apply_hair_beard_review
from app.application.skin_body_review import apply_skin_body_review
from app.domain.hair_beard_observations import HairBeardObservations
from app.domain.services.appearance_extraction_eval import (
    AppearanceFixtureEntry,
    AppearanceFixtureManifest,
    AppearanceRunResult,
    ExpectedAttribute,
    ModelRuntimeConfig,
    ObservedAttribute,
    evaluate_appearance_runs,
)
from app.domain.services.context_builder import ContextBuilder
from app.domain.services.decision_context import OwnerScope
from app.domain.services.image_suitability import (
    assess_body_suitability,
    assess_skin_suitability,
)
from app.domain.skin_body_observations import (
    BODY_CLARIFIED_PROMPT_VERSION,
    BODY_LEGACY_PROMPT_VERSION,
    CONTRACT_VERSION,
    SUPPORTED_SKIN_CODES,
    SkinBodyObservations,
    approved_reference,
    body_prompt_rules,
    clarified_prompt_rules,
    validate_skin_reference,
)
from app.domain.skin_body_profile import body_proportions, positive_cm
from app.domain.value_objects import AppearanceProfile, GarmentProfile
from app.infrastructure.external.knowledge import CatalogKnowledgeSource
from tests.synthetic_appearance_fixtures import build_synthetic_robustness_suite

USER = uuid4()
SYNTHETIC_TEST_REF = {
    code: f"Synthetic-only test shade {code}" for code in SUPPORTED_SKIN_CODES
}


def _chat_ok(face_shape="oval", confidence=0.9, **extra):
    def _chat(*, host, model, timeout_s, image_b64, prompt):
        _chat.captured = {"prompt": prompt, "model": model}
        return {"face_shape": face_shape, "confidence": confidence, **extra}

    _chat.captured = {}
    return _chat


def _adapter(chat_fn=None, **kwargs):
    return OllamaVisionAppearanceAdapter(
        host="http://vision-test:11434",
        model="test-vision",
        timeout_s=5.0,
        chat_fn=chat_fn or _chat_ok(),
        **kwargs,
    )


# ---------------------------------------------------------------------------
# 1. Production Prompt Activation Boundary (M3-2 Reconciliation)
# ---------------------------------------------------------------------------


def test_production_adapter_default_preserves_legacy_prompt_contract():
    chat = _chat_ok()
    adapter = _adapter(chat_fn=chat)
    assert adapter._prompt_variant == "legacy"
    assert adapter._prompt_version == LEGACY_PROMPT_VERSION == PRODUCTION_PROMPT_VERSION
    assert adapter._body_prompt_variant == "legacy"
    assert adapter._body_prompt_version == BODY_LEGACY_PROMPT_VERSION

    adapter.analyze(media_ref={}, user_id=USER, image_bytes=b"img")
    assert '"hair_beard":' not in chat.captured["prompt"]

    clarified = _adapter(chat_fn=chat, prompt_variant="clarified", body_prompt_variant="clarified")
    assert clarified._prompt_version == CLARIFIED_PROMPT_VERSION
    assert clarified._body_prompt_version == BODY_CLARIFIED_PROMPT_VERSION
    clarified.analyze(media_ref={}, user_id=USER, image_bytes=b"img", capture_scope="full_body")
    assert '"body_type": {"value": "average"' in chat.captured["prompt"]


# ---------------------------------------------------------------------------
# 2. Ambiguous-Subject Safety Readiness (M3-2 -> M3-3)
# ---------------------------------------------------------------------------


def test_ambiguous_subject_blocks_persistence_and_review_eligibility(monkeypatch):
    suite = {f.fixture_id: f for f in build_synthetic_robustness_suite()}
    multi_bytes = suite["R12_multiple_faces"].image_bytes
    upload = lambda: SimpleNamespace(content_type="image/png", file=io.BytesIO(multi_bytes))

    # MediaPipe detects >1 face -> ambiguous_subject
    monkeypatch.setattr(
        FacialProfileService,
        "run_mediapipe_safe",
        lambda self, **kwargs: (None, "ambiguous_subject"),
    )

    # 1) FacialProfileService refuses to merge/persist
    with pytest.raises(AppearanceAnalysisError) as exc_info:
        FacialProfileService().analyze_ephemeral(
            image_bytes=multi_bytes,
            appearance_profile=AppearanceProfile(
                faceShape="oval", skinTone="", bodyType="", styleType="", sourceRunId="r1"
            ),
        )
    assert exc_info.value.reason == "ambiguous_subject"

    # 2) CreateHairstyleImageRun fails closed without persisting or attaching observations
    class FakeRuns:
        def __init__(self):
            self.failed = None
            self.completed = None

        def get_by_idempotency(self, **_):
            return None

        def create(self, **_):
            return uuid4()

        def fail(self, *, run_id, user_id, error):
            self.failed = error

        def complete(self, **kwargs):
            self.completed = kwargs
            return True

    runs = FakeRuns()
    vlm_with_hb = _adapter(
        chat_fn=_chat_ok(
            face_shape="oval",
            hair_beard={"hair_type": {"value": "wavy", "visibility": "clear"}},
        )
    )
    CreateHairstyleImageRun(
        runs=runs,
        knowledge=CatalogKnowledgeSource(),
        appearance_port=vlm_with_hb,
    )(user_id=USER, image=upload(), idempotency_key=None)
    assert runs.completed is None
    assert runs.failed is not None
    assert runs.failed["details"]["reason"] == "ambiguous_subject"

    # 3) CreateBodyAppearanceRun fails closed on ambiguous_subject
    body_runs = FakeRuns()
    body_adapter = _adapter(
        chat_fn=lambda **_: {
            "subject": "single",
            "lighting": "usable",
            "skin_body": {
                "body_type": {
                    "value": "average",
                    "visibility": "clear",
                    "framing": "full_body",
                    "silhouette": "clear",
                    "pose": "neutral",
                    "perspective": "undistorted",
                }
            },
        }
    )
    CreateBodyAppearanceRun(
        runs=body_runs,
        analyze_body=body_adapter.analyze_body,
        adapter_id=body_adapter.adapter_id,
    )(user_id=USER, image=upload(), idempotency_key=None)
    assert body_runs.completed is None
    assert body_runs.failed["details"]["reason"] == "ambiguous_subject"

    # 4) Zero detected faces (no_face_detected) does NOT block dedicated body analysis
    monkeypatch.setattr(
        FacialProfileService,
        "run_mediapipe_safe",
        lambda self, **kwargs: (None, "no_face_detected"),
    )
    body_runs_zero = FakeRuns()
    CreateBodyAppearanceRun(
        runs=body_runs_zero,
        analyze_body=body_adapter.analyze_body,
        adapter_id=body_adapter.adapter_id,
    )(user_id=USER, image=upload(), idempotency_key=None)
    assert body_runs_zero.failed is None
    assert body_runs_zero.completed["result"]["observationStatus"] == "estimated"

    # 5) Review services reject any run flagged ambiguous_subject
    now = datetime.now(timezone.utc)
    ambig_run = SimpleNamespace(
        status="completed",
        run_type="hairstyle",
        result={
            "subjectAssociation": {"status": "ambiguous_subject"},
            "hairBeardObservations": {
                "hairType": {
                    "value": "wavy",
                    "source": "ollama-vision-v1",
                    "source_run_id": str(USER),
                    "algorithm_version": "hair-beard-vision-v1",
                    "status": "estimated",
                    "model_version": "test-vision",
                    "analysis_timestamp": now.isoformat(),
                }
            },
            "skinBodyObservations": {
                "bodyType": {
                    "value": "average",
                    "source": "ollama-vision-v1",
                    "source_run_id": str(USER),
                    "algorithm_version": CONTRACT_VERSION,
                    "status": "estimated",
                    "model_version": "test-vision",
                    "analysis_timestamp": now.isoformat(),
                }
            },
        },
    )
    fake_run_repo = SimpleNamespace(get_for_user=lambda **_: ambig_run)
    fake_user_repo = SimpleNamespace(update_profile=lambda **_: True, get_profile=lambda **_: {})
    with pytest.raises(Exception) as hb_err:
        apply_hair_beard_review(
            runs=fake_run_repo,
            user_state=fake_user_repo,
            user_id=USER,
            run_id=USER,
            selections={"hairType": None},
            expected_version=1,
            confirm_beard_clear=False,
        )
    assert getattr(hb_err.value, "status_code", None) == 422
    with pytest.raises(Exception) as sb_err:
        apply_skin_body_review(
            runs=fake_run_repo,
            user_state=fake_user_repo,
            user_id=USER,
            run_id=USER,
            selections={"bodyType": None},
            expected_version=1,
        )
    assert getattr(sb_err.value, "status_code", None) == 422


# ---------------------------------------------------------------------------
# 3. Beard Absence Safety Regressions (M3-2 -> M3-3)
# ---------------------------------------------------------------------------


def test_beard_absence_unknown_occlusion_and_atomic_clear_safeguards():
    now = datetime.now(timezone.utc)
    # Clearly assessable bare lower face -> beardPresent=False
    bare = HairBeardObservations.parse(
        {"beard_present": {"value": False, "visibility": "clear"}},
        source="ollama-vision-v1",
        model_version="test-vision",
        analysis_timestamp=now,
    )
    assert dict(bare.values) == {"beardPresent": False}

    # Lower-face cropped/occluded or unknown -> beardPresent omitted (never False)
    unclear = HairBeardObservations.parse(
        {"beard_present": {"value": False, "visibility": "occluded"}},
        source="ollama-vision-v1",
        model_version="test-vision",
        analysis_timestamp=now,
    )
    assert unclear is None

    # Contradictory beard details when beardPresent=False -> all beard fields stripped
    contradictory = HairBeardObservations.parse(
        {
            "hair_type": {"value": "straight", "visibility": "clear"},
            "beard_present": {"value": False, "visibility": "clear"},
            "beard_density": {"value": "dense", "visibility": "clear"},
            "beard_color": {"value": "black", "visibility": "clear"},
        },
        source="ollama-vision-v1",
        model_version="test-vision",
        analysis_timestamp=now,
    )
    assert dict(contradictory.values) == {"hairType": "straight"}

    # Atomic beard clearing in ContextBuilder
    ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id=str(USER)),
        style_profile={
            "beard_present": False,
            "beard_density": "dense",
            "beard_color": "black",
        },
    )
    assert ctx.context.appearance.beard.beard_present is False
    assert ctx.context.appearance.beard.beard_density is None
    assert ctx.context.appearance.beard.beard_color is None
    assert ctx.trace.fields["beard_density"].status == "cleared"


# ---------------------------------------------------------------------------
# 4. Skin Observation Contracts & Reference Enforcement
# ---------------------------------------------------------------------------


def test_skin_reference_enforcement_and_suitability():
    # Missing / empty reference -> fail closed
    assert approved_reference(None) == {}
    assert approved_reference({}) == {}
    empty_res = validate_skin_reference({})
    assert empty_res.is_runtime_ready is False
    assert empty_res.is_calibrated is False
    assert empty_res.is_owner_approved is False
    assert empty_res.is_production_authorized is False

    # Incomplete reference
    partial_res = validate_skin_reference({"w00": "Light warm"})
    assert partial_res.is_complete is False
    assert "incomplete_skin_code_coverage" in partial_res.errors

    # Structurally valid text-only reference is NOT calibrated or production-authorized
    text_only = validate_skin_reference(SYNTHETIC_TEST_REF)
    assert text_only.is_valid_structure is True
    assert text_only.is_complete is True
    assert text_only.is_runtime_ready is True
    assert text_only.is_calibrated is False
    assert text_only.is_production_authorized is False

    # Unsupported skin code rejected
    bad = validate_skin_reference({"fitzpatrick_1": "Invalid"})
    assert "unsupported_skin_codes" in bad.errors

    # SkinTone remains unknown when approved reference is absent
    now = datetime.now(timezone.utc)
    obs_no_ref = SkinBodyObservations.parse(
        {
            "skin_tone": {
                "value": "w01",
                "visibility": "clear",
                "lighting": "usable",
                "surface": "unobstructed",
            }
        },
        scope="face",
        skin_reference=None,
        source="ollama-vision-v1",
        model_version="test-vision",
        analysis_timestamp=now,
    )
    assert obs_no_ref is None

    # Supported synthetic reference parses skinTone with provenance
    obs_with_ref = SkinBodyObservations.parse(
        {
            "skin_tone": {
                "value": "w01",
                "visibility": "clear",
                "lighting": "usable",
                "surface": "unobstructed",
            }
        },
        scope="face",
        skin_reference=SYNTHETIC_TEST_REF,
        source="ollama-vision-v1",
        model_version="test-vision",
        analysis_timestamp=now,
        prompt_version=CLARIFIED_PROMPT_VERSION,
    )
    assert dict(obs_with_ref.values) == {"skinTone": "w01"}
    wire = obs_with_ref.to_wire("run-skin-1")
    assert wire["skinTone"]["prompt_version"] == CLARIFIED_PROMPT_VERSION
    assert wire["skinTone"]["confidence"] is None

    # Skin suitability flags
    suit_dark = assess_skin_suitability(
        skin_reference_available=True,
        skin_reference_calibrated=False,
        bare_skin_visible=True,
        lighting_usable=False,
        underexposure=True,
        mixed_or_colored_lighting=True,
    )
    assert suit_dark.assessable is False
    assert "uncalibrated_skin_reference" in suit_dark.reasons
    assert "underexposure" in suit_dark.reasons
    assert "mixed_or_colored_lighting" in suit_dark.reasons


# ---------------------------------------------------------------------------
# 5. Body Observation Contracts, Suitability & Measurements
# ---------------------------------------------------------------------------


def test_body_observation_parsing_suitability_and_manual_measurements():
    now = datetime.now(timezone.utc)

    # Partial valid response + invalid value + no fabricated measurements
    obs = SkinBodyObservations.parse(
        {
            "body_type": {
                "value": "average",
                "visibility": "clear",
                "framing": "full_body",
                "silhouette": "clear",
                "pose": "neutral",
                "perspective": "undistorted",
            },
            "body_shape": {
                "value": "athletic_invalid",
                "visibility": "clear",
                "framing": "full_body",
                "silhouette": "clear",
                "pose": "neutral",
                "perspective": "undistorted",
            },
            "height_cm": {"value": 175, "visibility": "clear"},
        },
        scope="full_body",
        skin_reference=None,
        source="ollama-vision-v1",
        model_version="test-vision",
        analysis_timestamp=now,
        prompt_version=BODY_CLARIFIED_PROMPT_VERSION,
    )
    assert dict(obs.values) == {"bodyType": "average"}
    assert "heightCm" not in dict(obs.values)

    # Flat list output (the qwen3-vl legacy failure mode) is rejected cleanly
    assert (
        SkinBodyObservations.parse(
            [{"body_type": "average", "body_shape": "rectangle"}],
            scope="full_body",
            skin_reference=None,
            source="ollama-vision-v1",
            model_version="test-vision",
            analysis_timestamp=now,
        )
        is None
    )

    # Body suitability distinguishes bodyShape from loose clothing
    suit_loose = assess_body_suitability(
        subject_count=1,
        full_body_framed=True,
        loose_or_bulky_clothing=True,
        waist_hip_shoulder_proportions_visible=False,
    )
    assert suit_loose.assessable is False
    assert "loose_or_bulky_clothing" in suit_loose.reasons
    assert suit_loose.metadata["attribute_assessability"]["bodyShape"] == (
        "unassessable_proportions_or_clothing_obscured"
    )

    # Manual measurements & derived ratios
    assert positive_cm(175) == 175.0
    assert positive_cm(-10) is None
    assert positive_cm(True) is None
    ratios = body_proportions({"waist_circumference_cm": 80, "hip_circumference_cm": 100})
    assert ratios["waistToHipCircumference"]["value"] == pytest.approx(0.8)
    assert "chestToWaistCircumference" not in ratios

    # ContextBuilder preserves manual authority and derived ratios
    ctx = ContextBuilder.build(
        owner=OwnerScope(is_authenticated=True, owner_id=str(USER)),
        style_profile={
            "body_type": "curvy",
            "waist_circumference_cm": 76.0,
            "hip_circumference_cm": 98.0,
        },
        skin_body_observations=obs,
    )
    assert ctx.context.appearance.body.body_type == "curvy"
    assert ctx.context.appearance.body.body_proportions["waistToHipCircumference"]["value"] == pytest.approx(76.0 / 98.0)


# ---------------------------------------------------------------------------
# 6. EXT-07 Harness Skin/Body & Subject Association Extensions
# ---------------------------------------------------------------------------


def test_ext07_harness_skin_body_and_subject_association_metrics():
    manifest = AppearanceFixtureManifest(
        manifest_version="ext07-m3-3-test",
        created_at="2026-12-11T00:00:00Z",
        fixtures=(
            AppearanceFixtureEntry(
                fixture_id="B01_base",
                asset_sha256="a" * 64,
                fixture_category="synthetic_robustness",
                evaluation_split="contract_only",
                subject_pseudonym="syn-b01",
                consent_status="synthetic_not_applicable",
                source_rights="synthetic_internal",
                capture_type="full_body",
                supported_domains=("body", "skin"),
                expected_attributes=(
                    ExpectedAttribute(
                        domain="body",
                        attribute="bodyType",
                        assessable=True,
                        expected_value="average",
                    ),
                    ExpectedAttribute(
                        domain="skin",
                        attribute="skinTone",
                        assessable=False,
                        ground_truth_status="unknown",
                        abstention_reason="missing_skin_reference",
                    ),
                ),
            ),
        ),
    )
    runs = (
        AppearanceRunResult(
            fixture_id="B01_base",
            run_index=1,
            observations=(
                ObservedAttribute(
                    domain="body",
                    attribute="bodyType",
                    emitted=True,
                    predicted_value="average",
                ),
                ObservedAttribute(
                    domain="skin",
                    attribute="skinTone",
                    emitted=False,
                    abstention_reason="missing_reference",
                ),
            ),
            suitability_diagnostics={
                "subject_association": {"status": "no_face_detected"},
                "body": {"status": "suitable", "reasons": []},
            },
        ),
    )
    report = evaluate_appearance_runs(
        manifest=manifest,
        runs=runs,
        runtime_config=ModelRuntimeConfig(
            adapter_id="ollama-vision-v1",
            model_name="qwen3-vl:4b-instruct",
            prompt_version=BODY_CLARIFIED_PROMPT_VERSION,
            skin_reference_configured=False,
            skin_reference_calibrated=False,
        ),
    )
    assert report["runtime_config"]["skin_reference_calibrated"] is False
    assert report["evidence_separation"]["contains_representative_human_evidence"] is False
    assert report["domains"]["body"]["per_attribute_emission"]["bodyType"] == {
        "emitted": 1,
        "total": 1,
    }
    assert report["suitability_diagnostics_summary"]["subject_association_counts"] == {
        "no_face_detected": 1
    }


# ---------------------------------------------------------------------------
# 7. Adapter Timeout & Runtime Failure Contracts
# ---------------------------------------------------------------------------


def test_body_adapter_timeout_and_runtime_failure():
    def _timeout(**_):
        raise httpx.ReadTimeout("timeout")

    with pytest.raises(AppearanceAnalysisError) as exc:
        _adapter(chat_fn=_timeout).analyze_body(image_bytes=b"img")
    assert exc.value.reason == "analyzer_timeout"
