"""Regression tests for Module 3 / WP-M3-2: Hair and Beard Intelligence,
Observation Extraction, Suitability Readiness, Prompt Contracts, and Evaluation.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest

from app.ai.vision_appearance_adapter import (
    AppearanceAnalysisError,
    LEGACY_PROMPT_VERSION,
    OllamaVisionAppearanceAdapter,
    PROMPT_VERSION as ADAPTER_PROMPT_VERSION,
)
from app.application.hair_beard_review import apply_hair_beard_review
from app.domain.hair_beard_observations import (
    ASSESSABILITY_PROMPT_VERSION,
    CONTRACT_VERSION,
    FOCUSED_PROMPT_VERSION,
    HairBeardObservations,
    PROMPT_VERSION as HB_PROMPT_VERSION,
    SOURCE,
)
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
from app.domain.services.image_suitability import (
    assess_beard_suitability,
    assess_hair_suitability,
    assess_subject_association,
)

USER = uuid4()
MARKER = b"wp-m3-2-synthetic-marker-bytes"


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
# 1. Hair Observation Extraction & Suitability
# ---------------------------------------------------------------------------


def test_hair_observation_extraction_supported_partial_and_unsupported():
    now = datetime.now(timezone.utc)
    raw = {
        "hair_type": {"value": "curly", "visibility": "clear"},
        "hair_density": {"value": "dense", "visibility": "clear"},
        "hair_length_category": {"value": "short", "visibility": "clear"},
        "hair_color": {"value": "dark_brown", "visibility": "clear"},
        "hairline_boundary_shape": {"value": "m_shaped", "visibility": "clear"},
        "hair_texture": {"value": "fine", "visibility": "clear"},  # manual-only, not extracted
        "hair_length_cm": {"value": 12.0, "visibility": "clear"},  # unauthorized cm extraction
    }
    obs = HairBeardObservations.parse(
        raw,
        source=SOURCE,
        model_version="test-vision",
        analysis_timestamp=now,
        prompt_version=HB_PROMPT_VERSION,
    )
    assert obs is not None
    assert dict(obs.values) == {
        "hairType": "curly",
        "hairDensity": "dense",
        "hairLengthCategory": "short",
        "hairColor": "dark_brown",
        "hairlineBoundaryShape": "m_shaped",
    }
    wire = obs.to_wire("run-1")
    assert wire["hairType"]["prompt_version"] == HB_PROMPT_VERSION
    assert wire["hairType"]["confidence"] is None
    assert wire["hairType"]["confirmed_by_user"] is False

    # Partial valid output + unsupported/unknown values
    partial_raw = {
        "hair_type": {"value": "kinky_unsupported", "visibility": "clear"},
        "hair_density": {"value": "medium", "visibility": "unclear"},
        "hair_color": {"value": "black", "visibility": "clear"},
        "hairline_boundary_shape": None,
    }
    partial = HairBeardObservations.parse(
        partial_raw,
        source=SOURCE,
        model_version="test-vision",
        analysis_timestamp=now,
    )
    assert partial is not None
    assert dict(partial.values) == {"hairColor": "black"}


def test_hair_suitability_missing_occlusion_partial_framing_and_ambiguity():
    missing_hair = assess_hair_suitability(
        subject_present=True,
        hair_region_visible=False,
    )
    assert missing_hair.assessable is False
    assert "hair_region_not_visible" in missing_hair.reasons

    occluded = assess_hair_suitability(
        subject_present=True,
        hair_region_visible=True,
        headwear_or_occlusion=True,
        motion_blur=True,
        lighting_usable=False,
    )
    assert occluded.assessable is False
    assert set(occluded.reasons) == {"hair_occluded", "motion_blur", "unusable_lighting"}

    # Low resolution remains experimental and does not enforce unless explicitly requested
    low_res = assess_hair_suitability(
        subject_present=True,
        hair_region_visible=True,
        low_resolution=True,
    )
    assert low_res.assessable is True
    assert low_res.is_experimental is True
    assert low_res.production_enforcement_enabled is False

    # Partial framing & styling ambiguity annotate per-attribute assessability
    partial_frame = assess_hair_suitability(
        subject_present=True,
        hair_region_visible=True,
        hair_partially_outside=True,
        styling_or_extension_ambiguity=True,
    )
    assert partial_frame.assessable is True
    attr_map = partial_frame.metadata["attribute_assessability"]
    assert attr_map["hairLengthCategory"] == "ambiguous_styling_or_extensions"
    assert attr_map["hairCoveragePattern"] == "unassessable_partially_outside_frame"
    assert attr_map["hairDensity"] == "ambiguous_styling_or_extensions"


# ---------------------------------------------------------------------------
# 2. Beard Observation Extraction, Suitability & Contradictions
# ---------------------------------------------------------------------------


def test_beard_observation_present_absent_unknown_and_contradictory():
    now = datetime.now(timezone.utc)
    present = HairBeardObservations.parse(
        {
            "beard_present": {"value": True, "visibility": "clear"},
            "beard_density": {"value": "medium", "visibility": "clear"},
            "beard_length_category": {"value": "stubble", "visibility": "clear"},
            "beard_color": {"value": "black", "visibility": "clear"},
        },
        source=SOURCE,
        model_version="test-vision",
        analysis_timestamp=now,
    )
    assert present is not None
    assert dict(present.values) == {
        "beardPresent": True,
        "beardDensity": "medium",
        "beardLengthCategory": "stubble",
        "beardColor": "black",
    }

    absent = HairBeardObservations.parse(
        {"beard_present": {"value": False, "visibility": "clear"}},
        source=SOURCE,
        model_version="test-vision",
        analysis_timestamp=now,
    )
    assert absent is not None
    assert dict(absent.values) == {"beardPresent": False}

    # Missing/unclear beard_present must remain unknown (None), never False
    unknown = HairBeardObservations.parse(
        {
            "hair_color": {"value": "brown", "visibility": "clear"},
            "beard_present": {"value": False, "visibility": "cropped"},
        },
        source=SOURCE,
        model_version="test-vision",
        analysis_timestamp=now,
    )
    assert unknown is not None
    assert dict(unknown.values) == {"hairColor": "brown"}
    assert "beardPresent" not in dict(unknown.values)

    # Contradictory beard_present=False + beard_density -> strips all beard fields, keeps valid hair
    contradictory = HairBeardObservations.parse(
        {
            "hair_type": {"value": "wavy", "visibility": "clear"},
            "beard_present": {"value": False, "visibility": "clear"},
            "beard_density": {"value": "dense", "visibility": "clear"},
        },
        source=SOURCE,
        model_version="test-vision",
        analysis_timestamp=now,
    )
    assert contradictory is not None
    assert dict(contradictory.values) == {"hairType": "wavy"}


def test_beard_suitability_distinguishes_absent_cropped_and_occluded():
    bare = assess_beard_suitability(
        lower_face_visible=True,
        chin_and_jaw_visible=True,
        beard_region_occluded=False,
        beard_present_observed=False,
    )
    assert bare.assessable is True
    assert bare.metadata["beard_presence_state"] == "beard_present_false"

    cropped = assess_beard_suitability(
        lower_face_visible=False,
        chin_and_jaw_visible=False,
        lower_face_cropped=True,
    )
    assert cropped.assessable is False
    assert cropped.metadata["beard_presence_state"] == "beard_region_not_visible"
    assert "lower_face_cropped" in cropped.reasons

    occluded = assess_beard_suitability(
        lower_face_visible=True,
        chin_and_jaw_visible=True,
        face_covering_present=True,
        hand_or_object_occluding=True,
    )
    assert occluded.assessable is False
    assert occluded.metadata["beard_presence_state"] == "insufficient_evidence"


# ---------------------------------------------------------------------------
# 3. Prompt Variants, Adapter Contracts & Ambiguous-Subject Ownership
# ---------------------------------------------------------------------------


def test_prompt_variants_and_candidate_extraction_contracts():
    chat_clarified = _chat_ok(
        hair_beard={"hair_type": {"value": "straight", "visibility": "clear"}}
    )
    adapter_clarified = _adapter(chat_fn=chat_clarified, prompt_variant="clarified")
    prof = adapter_clarified.analyze(
        media_ref={"key": "k"}, user_id=USER, image_bytes=MARKER
    )
    assert adapter_clarified._prompt_version == ADAPTER_PROMPT_VERSION
    assert '"hair_beard":' in chat_clarified.captured["prompt"]
    assert prof.hair_beard_observations is not None
    assert prof.hair_beard_observations.prompt_version == ADAPTER_PROMPT_VERSION

    chat_legacy = _chat_ok()
    adapter_legacy = _adapter(chat_fn=chat_legacy, prompt_variant="legacy")
    assert adapter_legacy._prompt_version == LEGACY_PROMPT_VERSION

    # Candidate focused & assessability prompts
    focused_adapter = _adapter(
        chat_fn=lambda **_: {
            "subject": "single",
            "hair_beard": {"beard_present": {"value": False, "visibility": "clear"}},
        }
    )
    focused_res = focused_adapter.analyze_hair_beard_candidate(
        image_bytes=MARKER, variant="focused"
    )
    assert focused_res["prompt_version"] == FOCUSED_PROMPT_VERSION
    assert dict(focused_res["observations"].values) == {"beardPresent": False}

    assess_adapter = _adapter(
        chat_fn=lambda **_: {
            "subject": "single",
            "hair_beard": {
                "hair_color": {"assessable": True, "value": "black"},
                "beard_present": {
                    "assessable": False,
                    "value": None,
                    "reason": "lower_face_cropped",
                },
            },
        }
    )
    assess_res = assess_adapter.analyze_hair_beard_candidate(
        image_bytes=MARKER, variant="assessability"
    )
    assert assess_res["prompt_version"] == ASSESSABILITY_PROMPT_VERSION
    assert dict(assess_res["observations"].values) == {"hairColor": "black"}
    assert assess_res["assessability"]["beardPresent"] == {
        "assessable": False,
        "reason": "lower_face_cropped",
    }


def test_adapter_malformed_json_timeout_and_ambiguous_subject():
    def _timeout(**_):
        raise httpx.ReadTimeout("timed out")

    with pytest.raises(AppearanceAnalysisError) as exc_to:
        _adapter(chat_fn=_timeout).analyze(
            media_ref={"key": "k"}, user_id=USER, image_bytes=MARKER
        )
    assert exc_to.value.reason == "analyzer_timeout"

    def _non_dict(**_):
        return ["not-a-dict"]

    with pytest.raises(AppearanceAnalysisError) as exc_inv:
        _adapter(chat_fn=_non_dict).analyze(
            media_ref={"key": "k"}, user_id=USER, image_bytes=MARKER
        )
    assert exc_inv.value.reason == "invalid_analyzer_response"

    # Ambiguous-subject ownership check (MediaPipe sees 2 faces while VLM emitted round)
    assoc = assess_subject_association(mediapipe_face_count=2, vlm_face_shape="round")
    assert assoc["status"] == "ambiguous_subject"
    assert assoc["reject_face_anchored_observations"] is True
    assert assoc["vlm_emitted_despite_ambiguity"] is True

    # MediaPipe 0 faces does not automatically prove hair/body is unassessable
    mp_zero = assess_subject_association(mediapipe_face_count=0, vlm_face_shape="oval")
    assert mp_zero["status"] == "mediapipe_no_face_vlm_present"
    assert mp_zero["reject_face_anchored_observations"] is False


# ---------------------------------------------------------------------------
# 4. Module 2 Review Compatibility & ContextBuilder Integration
# ---------------------------------------------------------------------------


def test_review_integration_selective_acceptance_and_no_accidental_beard_clear():
    run_id = uuid4()
    now = datetime.now(timezone.utc)
    obs = HairBeardObservations.parse(
        {
            "hair_type": {"value": "wavy", "visibility": "clear"},
            "hair_color": {"value": "brown", "visibility": "clear"},
        },
        source=SOURCE,
        model_version="test-vision",
        analysis_timestamp=now,
    )
    assert obs is not None
    run_record = SimpleNamespace(
        id=run_id,
        status="completed",
        run_type="hairstyle",
        result={"hairBeardObservations": obs.to_wire(str(run_id))},
    )

    captured: dict = {}

    class _Runs:
        def get_for_user(self, *, user_id, run_id):
            return run_record

    class _UserState:
        def update_profile(
            self, *, user_id, current_appearance, expected_version, accepted_evidence, review_confirmed_beard_clear
        ):
            captured["values"] = current_appearance
            captured["evidence"] = accepted_evidence
            captured["expected_version"] = expected_version
            return True

        def get_profile(self, *, user_id):
            return {"version": 2, "styleProfile": captured["values"]}

    res = apply_hair_beard_review(
        runs=_Runs(),
        user_state=_UserState(),
        user_id=USER,
        run_id=run_id,
        selections={"hairType": None, "hairColor": "black"},
        expected_version=1,
        confirm_beard_clear=False,
    )
    assert res["styleProfile"] == {"hair_type": "wavy", "hair_color": "black"}
    # Accepted observation keeps confirmed_by_user=False; manual replacement omits AI evidence
    assert captured["evidence"]["hair_type"]["confirmed_by_user"] is False
    assert "hair_color" not in captured["evidence"]

    # ContextBuilder preserves BeardGroomingSnapshot when beardPresent is unknown
    ctx_res = ContextBuilder().build(
        style_profile={"beard_density": "dense"},
    )
    assert ctx_res.context.appearance.beard.beard_present is None
    assert ctx_res.context.appearance.beard.beard_density == "dense"


# ---------------------------------------------------------------------------
# 5. EXT-07 Evaluation Harness & Suitability Diagnostics Integration
# ---------------------------------------------------------------------------


def test_ext07_harness_records_suitability_diagnostics_and_abstention_denominators():
    manifest = AppearanceFixtureManifest(
        manifest_version="m3-2-synthetic-test",
        created_at="2026-12-11T00:00:00Z",
        fixtures=(
            AppearanceFixtureEntry(
                fixture_id="F01_base",
                asset_sha256="a" * 64,
                fixture_category="synthetic_robustness",
                evaluation_split="contract_only",
                consent_status="synthetic_generated",
                source_rights="internal_synthetic",
                capture_type="frontal_face",
                supported_domains=("hair", "beard"),
                expected_attributes=(
                    ExpectedAttribute("beardPresent", "beard", assessable=False),
                    ExpectedAttribute("hairColor", "hair", assessable=True, expected_value="black"),
                ),
            ),
        ),
    )
    runs = (
        AppearanceRunResult(
            fixture_id="F01_base",
            run_index=0,
            observations=(
                ObservedAttribute("hairColor", "hair", emitted=True, predicted_value="black"),
            ),
            latency_ms=850.0,
            suitability_diagnostics={
                "beard": {"status": "unsuitable", "reasons": ["lower_face_cropped"]},
                "hair": {"status": "suitable", "reasons": []},
            },
        ),
    )
    report = evaluate_appearance_runs(
        manifest,
        runs,
        ModelRuntimeConfig(
            adapter_id="ollama-vision-v1",
            model_name="qwen3-vl:4b-instruct",
            prompt_version=ADAPTER_PROMPT_VERSION,
            is_live_model=True,
        ),
    )
    assert report["evidence_separation"]["contains_representative_human_evidence"] is False
    assert report["suitability_diagnostics_summary"]["status_counts"]["beard"] == {"unsuitable": 1}
    assert report["suitability_diagnostics_summary"]["reason_counts"]["beard"] == {
        "lower_face_cropped": 1
    }
    assert report["domains"]["beard"]["metrics"]["correct_abstention_rate"] == 1.0
    assert report["domains"]["hair"]["metrics"]["assessable_coverage"] == 1.0
