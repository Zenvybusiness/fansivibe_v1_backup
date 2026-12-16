"""Regression tests for Module 3 / WP-M3-1b: Shared Image Validation,
Evidence-Preserving Preprocessing, Domain Suitability, Skin-Reference Tooling,
Synthetic Robustness Fixtures, and EXT-07 Harness Extensions.
"""

from __future__ import annotations

import io
from types import SimpleNamespace
from uuid import uuid4

import httpx
from PIL import Image
import pytest

from app.ai.mediapipe_face_adapter import decode_rgb_image
from app.ai.vision_appearance_adapter import (
    AppearanceAnalysisError,
    OllamaVisionAppearanceAdapter,
)
from app.api.errors import ApiError
from app.application.analysis import (
    CreateBodyAppearanceRun,
    CreateHairstyleImageRun,
    CreateOutfitRun,
    EphemeralHairstyleAnalysis,
    EphemeralOutfitAnalysis,
)
from app.application.image_validation import (
    ImageValidationError,
    PREPROCESSING_VERSION,
    validate_and_normalize_image,
)
from app.domain.services.appearance_extraction_eval import (
    AppearanceFixtureEntry,
    AppearanceFixtureManifest,
    AppearanceRunResult,
    ExpectedAttribute,
    ModelRuntimeConfig,
    ObservedAttribute,
    PROPOSED_THRESHOLDS,
    evaluate_appearance_runs,
)
from app.domain.services.image_suitability import (
    EXPERIMENTAL_QUALITY_THRESHOLDS,
    assess_beard_suitability,
    assess_body_suitability,
    assess_face_suitability,
    assess_hair_suitability,
    assess_skin_suitability,
)
from app.domain.skin_body_observations import (
    SUPPORTED_SKIN_CODES,
    approved_reference,
    validate_skin_reference,
)
from app.domain.value_objects import GarmentProfile
from app.infrastructure.external.knowledge import CatalogKnowledgeSource
from tests.synthetic_appearance_fixtures import build_synthetic_robustness_suite


def _make_image_bytes(
    *,
    fmt: str = "JPEG",
    size: tuple[int, int] = (64, 48),
    mode: str = "RGB",
    color: tuple[int, ...] = (120, 140, 160),
    exif_orientation: int | None = None,
) -> bytes:
    img = Image.new(mode, size, color)
    buf = io.BytesIO()
    kwargs: dict[str, object] = {"format": fmt}
    if exif_orientation is not None and fmt == "JPEG":
        exif = Image.Exif()
        exif[274] = exif_orientation
        kwargs["exif"] = exif.tobytes()
    img.save(buf, **kwargs)
    return buf.getvalue()


def _upload(raw: bytes, content_type: str = "image/jpeg", size: int | None = None):
    return SimpleNamespace(
        content_type=content_type,
        size=len(raw) if size is None else size,
        file=io.BytesIO(raw),
    )


# ---------------------------------------------------------------------------
# 1. Shared Image Validation & Evidence-Preserving Preprocessing
# ---------------------------------------------------------------------------


def test_shared_validation_rejects_empty_corrupt_and_unsupported_inputs():
    with pytest.raises(ImageValidationError) as exc_empty:
        validate_and_normalize_image(b"", "image/jpeg")
    assert exc_empty.value.reason == "invalid_image"

    with pytest.raises(ImageValidationError) as exc_corrupt:
        validate_and_normalize_image(b"\xff\xd8\xff\xe0corrupt-data", "image/jpeg")
    assert exc_corrupt.value.reason == "invalid_image"

    with pytest.raises(ImageValidationError) as exc_mime:
        validate_and_normalize_image(b"GIF89a123456", "image/gif")
    assert exc_mime.value.reason == "unsupported_format"

    png_bytes = _make_image_bytes(fmt="PNG")
    with pytest.raises(ImageValidationError) as exc_mismatch:
        validate_and_normalize_image(png_bytes, "image/jpeg")
    assert exc_mismatch.value.reason == "invalid_image"


def test_shared_validation_rejects_oversized_file_and_excessive_dimensions():
    valid = _make_image_bytes(fmt="JPEG", size=(8, 8))
    with pytest.raises(ImageValidationError) as exc_size:
        validate_and_normalize_image(valid, "image/jpeg", max_file_bytes=10)
    assert exc_size.value.reason == "oversized_image"

    wide = _make_image_bytes(fmt="PNG", size=(5000, 10))
    with pytest.raises(ImageValidationError) as exc_edge:
        validate_and_normalize_image(wide, "image/png")
    assert exc_edge.value.reason == "oversized_image"


def test_shared_validation_exif_orientation_aspect_ratio_and_transparency():
    # Stored 64x48 with EXIF Orientation=6 (90 CW) -> oriented 48x64
    rotated_jpg = _make_image_bytes(fmt="JPEG", size=(64, 48), exif_orientation=6)
    val = validate_and_normalize_image(rotated_jpg, "image/jpeg")
    assert val.original_width == 64 and val.original_height == 48
    assert val.oriented_width == 48 and val.oriented_height == 64
    assert val.exif_transposed is True
    assert val.pil_image.info == {}
    assert val.preprocessing_version == PREPROCESSING_VERSION

    # Aspect-ratio preservation on VLM downscale (2400x1200 -> 1920x960, no crop)
    large_png = _make_image_bytes(fmt="PNG", size=(2400, 1200), mode="RGBA", color=(10, 20, 30, 128))
    val_large = validate_and_normalize_image(large_png, "image/png")
    assert val_large.had_alpha is True
    assert val_large.normalized_mode == "RGBA"
    assert val_large.oriented_width == 2400 and val_large.oriented_height == 1200
    assert val_large.processed_width == 1920 and val_large.processed_height == 960
    assert val_large.was_resized_for_vlm is True

    # MediaPipe decode_rgb_image also transposes EXIF orientation
    mp_rgb, mp_w, mp_h = decode_rgb_image(rotated_jpg)
    assert (mp_w, mp_h) == (48, 64)
    assert mp_rgb.mode == "RGB"


def test_authenticated_and_ephemeral_paths_enforce_equivalent_validation():
    class _FakeRuns:
        def get_by_idempotency(self, **_):
            return None

        def create(self, **_):
            return uuid4()

    class _NoopAppearance:
        adapter_id = "stub"

        def analyze(self, **_):
            raise AssertionError("must not run on invalid bytes")

    class _NoopGarment:
        adapter_id = "stub-garment"

        def analyze(self, **_):
            return GarmentProfile(category="tops", colors=("navy",))

    knowledge = CatalogKnowledgeSource()
    bad_upload = _upload(b"not-a-real-jpeg", "image/jpeg")

    outfit_auth = CreateOutfitRun(
        runs=_FakeRuns(),
        knowledge=knowledge,
        garment_port=_NoopGarment(),
        appearance_port=_NoopAppearance(),
    )
    outfit_eph = EphemeralOutfitAnalysis(
        knowledge=knowledge,
        appearance_port=_NoopAppearance(),
        garment_port=_NoopGarment(),
    )
    hair_auth = CreateHairstyleImageRun(
        runs=_FakeRuns(),
        knowledge=knowledge,
        appearance_port=_NoopAppearance(),
    )
    hair_eph = EphemeralHairstyleAnalysis(
        knowledge=knowledge,
        appearance_port=_NoopAppearance(),
    )
    body_auth = CreateBodyAppearanceRun(
        runs=_FakeRuns(),
        analyze_body=lambda **_: None,
        adapter_id="stub",
    )

    for call in (
        lambda: outfit_auth(user_id=uuid4(), image=bad_upload),
        lambda: outfit_eph(image=_upload(b"not-a-real-jpeg", "image/jpeg")),
        lambda: hair_auth(user_id=uuid4(), image=_upload(b"not-a-real-jpeg", "image/jpeg")),
        lambda: hair_eph(image=_upload(b"not-a-real-jpeg", "image/jpeg")),
        lambda: body_auth(user_id=uuid4(), image=_upload(b"not-a-real-jpeg", "image/jpeg"), idempotency_key=None),
    ):
        with pytest.raises(ApiError) as exc:
            call()
        assert exc.value.status_code == 422


# ---------------------------------------------------------------------------
# 2. Domain-Specific Suitability Readiness & Fail-Closed Contracts
# ---------------------------------------------------------------------------


def test_domain_suitability_checks_and_experimental_threshold_flags():
    for thr in EXPERIMENTAL_QUALITY_THRESHOLDS.values():
        assert thr.is_experimental is True
        assert thr.approved is False
        assert thr.production_enforcement_enabled is False

    # Face: missing, multi-face, pose rejected, occlusion, experimental width
    assert assess_face_suitability(face_count=0).reasons == ("no_face_detected",)
    assert assess_face_suitability(face_count=2).reasons == ("ambiguous_subject",)
    assert assess_face_suitability(face_count=1, pose_quality="geometry_rejected").reasons == ("pose_out_of_bounds",)
    assert assess_face_suitability(face_count=1, facial_occlusion=True).reasons == ("facial_occlusion",)
    low_w = assess_face_suitability(face_count=1, face_width_px=32.0)
    assert low_w.assessable is True  # Not enforced in production without calibration
    assert low_w.is_experimental is True
    assert low_w.production_enforcement_enabled is False

    # Beard: bare visible vs occluded (never infer beardPresent=False when occluded)
    bare_ok = assess_beard_suitability(lower_face_visible=True, chin_and_jaw_visible=True, beard_region_occluded=False)
    assert bare_ok.assessable is True and bare_ok.status == "suitable"
    occluded_beard = assess_beard_suitability(lower_face_visible=True, chin_and_jaw_visible=True, beard_region_occluded=True)
    assert occluded_beard.assessable is False and "beard_region_occluded" in occluded_beard.reasons

    # Hair, Skin, Body
    assert assess_hair_suitability(subject_present=True, hair_region_visible=False).assessable is False
    skin_no_ref = assess_skin_suitability(skin_reference_available=False, bare_skin_visible=True, lighting_usable=True)
    assert skin_no_ref.assessable is False and "missing_skin_reference" in skin_no_ref.reasons
    body_bad = assess_body_suitability(subject_count=1, full_body_framed=False)
    assert body_bad.assessable is False and "unsuitable_body_framing" in body_bad.reasons


# ---------------------------------------------------------------------------
# 3. Skin-Reference Validation Tooling
# ---------------------------------------------------------------------------


def test_skin_reference_validation_tooling_and_fail_closed_calibration():
    assert approved_reference({}) == {}

    empty_res = validate_skin_reference({})
    assert empty_res.is_runtime_ready is False
    assert empty_res.is_calibrated is False
    assert set(empty_res.missing_codes) == set(SUPPORTED_SKIN_CODES)

    full_map = {code: f"Reference shade {code}" for code in SUPPORTED_SKIN_CODES}
    text_only = validate_skin_reference(full_map)
    assert text_only.is_valid_structure is True
    assert text_only.is_complete is True
    assert text_only.is_runtime_ready is True
    # Descriptive text alone NEVER establishes colorimetric calibration
    assert text_only.is_calibrated is False
    assert "missing_calibration_provenance" in text_only.metadata_warnings

    dup_map = dict(full_map)
    dup_map["c01"] = dup_map["w00"]
    dup_res = validate_skin_reference(dup_map)
    assert dup_res.is_valid_structure is False
    assert "duplicate_or_conflicting_labels" in dup_res.errors

    bad_code_res = validate_skin_reference({"z99": "bad", "w00": ""})
    assert "unsupported_skin_codes" in bad_code_res.errors
    assert "empty_reference_descriptions" in bad_code_res.errors


# ---------------------------------------------------------------------------
# 4. Runtime & Output Contracts
# ---------------------------------------------------------------------------


def test_vision_adapter_runtime_errors_and_provenance(monkeypatch):
    valid_bytes = _make_image_bytes(fmt="JPEG", size=(32, 32))

    # Model unavailable
    from app.config.settings import get_settings

    monkeypatch.setenv("FANSIVIBE_DISABLE_VISION", "1")
    get_settings.cache_clear()
    try:
        with pytest.raises(AppearanceAnalysisError) as exc_unavail:
            OllamaVisionAppearanceAdapter(chat_fn=lambda **_: {}).analyze(
                media_ref={"key": "k"}, user_id=uuid4(), image_bytes=valid_bytes
            )
        assert exc_unavail.value.reason == "analyzer_unavailable"
    finally:
        monkeypatch.delenv("FANSIVIBE_DISABLE_VISION", raising=False)
        get_settings.cache_clear()

    # Timeout
    def _timeout(**_):
        raise httpx.ReadTimeout("timeout")

    with pytest.raises(AppearanceAnalysisError) as exc_to:
        OllamaVisionAppearanceAdapter(chat_fn=_timeout).analyze(
            media_ref={"key": "k"}, user_id=uuid4(), image_bytes=valid_bytes
        )
    assert exc_to.value.reason == "analyzer_timeout"

    # Malformed output
    with pytest.raises(AppearanceAnalysisError) as exc_bad:
        OllamaVisionAppearanceAdapter(chat_fn=lambda **_: "not-a-dict").analyze(
            media_ref={"key": "k"}, user_id=uuid4(), image_bytes=valid_bytes
        )
    assert exc_bad.value.reason == "invalid_analyzer_response"

    # Valid observation provenance
    prof = OllamaVisionAppearanceAdapter(
        model="qwen3-vl:4b-instruct",
        chat_fn=lambda **_: {"face_shape": "oval", "confidence": 0.85},
    ).analyze(media_ref={"key": "k"}, user_id=uuid4(), image_bytes=valid_bytes)
    assert prof.face_shape_evidence is not None
    assert prof.face_shape_evidence.model_version == "qwen3-vl:4b-instruct"
    assert prof.face_shape_evidence.confirmed_by_user is False


# ---------------------------------------------------------------------------
# 5. Synthetic Robustness Fixtures & EXT-07 Harness Separation
# ---------------------------------------------------------------------------


def test_synthetic_robustness_suite_and_ext07_separation():
    suite = build_synthetic_robustness_suite()
    transforms = {f.transform for f in suite}
    for expected_transform in (
        "blur",
        "reduced_resolution",
        "rotation",
        "orientation_metadata",
        "cropping",
        "partial_occlusion",
        "exposure_changes",
        "uneven_lighting",
        "contrast_changes",
        "invalid_image_bytes",
        "missing_relevant_regions",
        "multiple_synthetic_faces",
    ):
        assert expected_transform in transforms

    entries = []
    runs = []
    for f in suite[:4]:
        entries.append(
            AppearanceFixtureEntry(
                fixture_id=f.fixture_id,
                asset_sha256=f.asset_sha256,
                fixture_category="synthetic_robustness",
                evaluation_split="contract_only",
                consent_status="synthetic_generated",
                source_rights="procedural_pillow_test_fixture",
                capture_type="frontal_face",
                supported_domains=("face", "beard"),
                transformation_provenance={
                    "source_fixture_id": f.source_fixture_id,
                    "transform": f.transform,
                    "params": f.transform_params,
                },
                expected_attributes=(
                    ExpectedAttribute(
                        attribute="faceShape",
                        domain="face",
                        assessable=f.expected_assessable,
                        expected_value="oval" if f.expected_assessable else None,
                    ),
                ),
            )
        )
        runs.append(
            AppearanceRunResult(
                fixture_id=f.fixture_id,
                run_index=0,
                observations=(
                    ObservedAttribute(
                        attribute="faceShape",
                        domain="face",
                        emitted=f.expected_assessable,
                        predicted_value="oval" if f.expected_assessable else None,
                    ),
                ),
            )
        )

    manifest = AppearanceFixtureManifest(
        manifest_version="wp-m3-1b-synth-v1",
        created_at="2026-12-11T00:00:00Z",
        fixtures=tuple(entries),
    )
    cfg = ModelRuntimeConfig(
        adapter_id="ollama-vision-v1",
        model_name="qwen3-vl:4b-instruct",
        preprocessing_version=PREPROCESSING_VERSION,
        is_live_model=False,
    )
    report = evaluate_appearance_runs(manifest, runs, cfg)
    assert report["runtime_config"]["preprocessing_version"] == PREPROCESSING_VERSION
    assert report["evidence_separation"]["contains_representative_human_evidence"] is False
    assert report["evidence_separation"]["synthetic_fixture_count"] == 4
    assert all(approved is False for approved in report["proposed_thresholds_approved"].values())
    assert all(p.is_approved is False for p in PROPOSED_THRESHOLDS.values())
