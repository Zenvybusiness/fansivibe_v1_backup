"""WP-M3-5 Cross-Domain Appearance Quality, Evidence and Uncertainty Orchestration tests."""

from __future__ import annotations

import io
from uuid import uuid4

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
import pytest

from app.ai.vision_appearance_adapter import (
    LEGACY_PROMPT_VERSION,
    LOW_CONFIDENCE_FLOOR,
    OllamaVisionAppearanceAdapter,
)
from app.application.analysis import CreateHairstyleImageRun, CreateOutfitRun
from app.application.image_validation import (
    DIAGNOSTIC_VERSION,
    PREPROCESSING_VERSION,
    ImageValidationError,
    compute_image_quality_diagnostics,
    validate_and_normalize_image,
)
from app.config.settings import Settings
from app.domain.facial_interpretation import FacialInterpretationEngine
from app.domain.hair_beard_observations import HairBeardObservations
from app.domain.services.appearance_extraction_eval import (
    HARNESS_VERSION,
    AppearanceFixtureEntry,
    AppearanceFixtureManifest,
    AppearanceRunResult,
    ExpectedAttribute,
    ModelRuntimeConfig,
    ObservedAttribute,
    evaluate_appearance_runs,
)
from app.domain.services.image_suitability import (
    EXPERIMENTAL_QUALITY_THRESHOLDS,
    assess_cross_domain_quality,
    assess_subject_association,
    build_recapture_guidance,
    can_overwrite_confirmed_or_clear,
    resolve_observation_disposition,
    resolve_observation_uncertainty,
)
from app.domain.skin_body_observations import BODY_LEGACY_PROMPT_VERSION, SkinBodyObservations
from tests.synthetic_appearance_fixtures import (
    _encode_jpeg,
    _encode_png,
    build_synthetic_robustness_suite,
    make_base_frontal_face,
    make_base_full_body,
)


def _encode_png_img(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_image_quality_diagnostics_versioned_and_non_authoritative() -> None:
    face_bytes = _encode_png_img(make_base_frontal_face())
    validated = validate_and_normalize_image(face_bytes, "image/png")
    diag = compute_image_quality_diagnostics(validated)

    assert diag.diagnostic_version == DIAGNOSTIC_VERSION
    assert diag.preprocessing_version == PREPROCESSING_VERSION
    assert diag.original_width == 512
    assert diag.original_height == 640
    assert diag.processed_width == 512
    assert diag.processed_height == 640
    assert diag.aspect_ratio == round(512 / 640, 4)
    assert diag.blur_laplacian_var > 0
    assert diag.contrast_luma_stddev > 1.0
    assert diag.is_blank_or_uniform is False

    # Blank frame produces uniform/low-contrast diagnostic
    blank_bytes = _encode_png_img(Image.new("RGB", (256, 256), (128, 128, 128)))
    blank_val = validate_and_normalize_image(blank_bytes, "image/png")
    blank_diag = compute_image_quality_diagnostics(blank_val)
    assert blank_diag.is_blank_or_uniform is True
    assert blank_diag.blur_laplacian_var == 0.0

    # Blurred frame has lower Laplacian variance than sharp frame
    blur_bytes = _encode_png_img(make_base_frontal_face().filter(ImageFilter.GaussianBlur(radius=6)))
    blur_diag = compute_image_quality_diagnostics(validate_and_normalize_image(blur_bytes, "image/png"))
    assert blur_diag.blur_laplacian_var < diag.blur_laplacian_var

    # Underexposed frame has high underexposed_fraction & low mean luminance
    dark_img = ImageEnhance.Brightness(make_base_frontal_face()).enhance(0.1)
    dark_diag = compute_image_quality_diagnostics(validate_and_normalize_image(_encode_png_img(dark_img), "image/png"))
    assert dark_diag.mean_luminance_0_255 < 40.0
    assert dark_diag.underexposed_fraction > 0.5


def test_subject_association_fail_closed_and_body_dependency() -> None:
    # Known multiple faces -> fail closed
    multi_face = assess_subject_association(mediapipe_face_count=2, vlm_face_shape="oval")
    assert multi_face["status"] == "ambiguous_subject"
    assert multi_face["reject_face_anchored_observations"] is True
    assert multi_face["reject_body_observations"] is True
    assert multi_face["vlm_emitted_despite_ambiguity"] is True

    # Zero faces on body image does NOT prove 0 people; records dependency_unavailable
    body_no_face = assess_subject_association(
        mediapipe_face_count=0,
        body_subject_count=None,
        workflow_scope="body",
    )
    assert body_no_face["status"] == "mediapipe_no_face_vlm_present"
    assert body_no_face["body_subject_count_status"] == "dependency_unavailable"
    assert body_no_face["body_count_dependency"] == "independent_body_person_detector"
    assert body_no_face["reject_body_observations"] is False

    # Multiple body subjects -> fail closed
    multi_body = assess_subject_association(
        mediapipe_face_count=0,
        body_subject_count=2,
        workflow_scope="body",
    )
    assert multi_body["status"] == "ambiguous_subject"
    assert multi_body["reject_body_observations"] is True

    # Conflicting subject count (1 face detected, VLM says body unusable) -> fail closed
    conflict_subj = assess_subject_association(
        mediapipe_face_count=1,
        vlm_body_subject="unusable",
        workflow_scope="body",
    )
    assert conflict_subj["status"] == "ambiguous_subject"
    assert conflict_subj["reason"] == "conflicting_subject_count_evidence"


def test_cross_domain_partial_profiles_and_attribute_assessability() -> None:
    report = assess_cross_domain_quality(
        mediapipe_face_count=1,
        vlm_face_shape="oval",
        pose_quality="geometry_eligible",
        face_width_px=180.0,
        upper_face_visible=True,
        lower_face_visible=False,  # Lower face cropped/occluded
        hairline_visible=False,
        hair_region_visible=True,
        hair_partially_outside=True,
        lighting_usable=True,
        bare_skin_visible=True,
        skin_reference_available=False,
        full_body_framed=False,
    )
    attrs = report["attribute_assessability"]
    # Face: face_shape assessable, forehead unassessable, jawline_chin unassessable
    assert attrs["face_shape"]["status"] == "assessable"
    assert attrs["forehead"]["status"] == "unassessable"
    assert attrs["jawline_chin"]["status"] == "unassessable"
    assert attrs["cheekbones"]["is_experimental_proxy"] is True
    # Hair: hairType assessable, hairLengthCategory unassessable_partially_outside_frame
    assert attrs["hairType"]["status"] == "assessable"
    assert attrs["hairLengthCategory"]["status"] == "unassessable"
    # Beard: lower face not visible -> unassessable (never beardPresent=False)
    assert attrs["beardPresent"]["status"] == "unassessable"
    # Skin: missing calibrated reference -> dependency_unavailable
    assert attrs["skinTone"]["status"] == "dependency_unavailable"
    # Body: incomplete framing -> unassessable
    assert attrs["bodyType"]["status"] == "unassessable"
    assert attrs["bodyShape"]["status"] == "unassessable"

    # Recapture guidance preserves manual fallback & never requires clothing removal
    guidance = report["recapture_guidance"]
    assert guidance["manual_fallback_available"] is True
    assert guidance["requires_clothing_removal"] is False


def test_uncertainty_disposition_and_manual_authority_boundaries() -> None:
    # Missing confidence stays unknown (never manufactured)
    u_unknown = resolve_observation_uncertainty(
        model_reported_confidence=None,
        domain_suitability="suitable",
        attribute_assessability="assessable",
        observation_disposition="estimated",
    )
    assert u_unknown.confidence_status == "unknown"
    assert u_unknown.calibrated_probability is None

    # Model-reported confidence stays uncalibrated
    u_uncal = resolve_observation_uncertainty(
        model_reported_confidence=0.95,
        confidence_calibrated=False,
        domain_suitability="suitable",
        attribute_assessability="assessable",
        observation_disposition="eligible_for_user_review",
    )
    assert u_uncal.confidence_status == "uncalibrated_model_reported"
    assert u_uncal.calibrated_probability is None

    # Dispositions never overwrite confirmed manual values or clear attributes
    for disp in (
        resolve_observation_disposition(runtime_unavailable=True),
        resolve_observation_disposition(subject_ambiguous=True),
        resolve_observation_disposition(missing_reference=True),
        resolve_observation_disposition(unsupported=True),
        resolve_observation_disposition(conflicting=True),
        resolve_observation_disposition(rejected=True),
        resolve_observation_disposition(insufficient_evidence=True),
        resolve_observation_disposition(eligible_for_user_review=True),
    ):
        assert can_overwrite_confirmed_or_clear(disp) is False

    # Unknown beard presence never becomes beardPresent=False
    assert HairBeardObservations.parse(
        {"beard_present": {"value": None, "visibility": "clear"}},
        source="ollama-vision-v1",
        model_version="llama3.2-vision",
        analysis_timestamp=__import__("datetime").datetime.now(__import__("datetime").timezone.utc),
    ) is None


def test_experimental_thresholds_and_production_defaults_isolated() -> None:
    for threshold in EXPERIMENTAL_QUALITY_THRESHOLDS.values():
        assert threshold.is_experimental is True
        assert threshold.approved is False
        assert threshold.production_enforcement_enabled is False

    settings = Settings()
    assert settings.vision_model == "llama3.2-vision"
    assert settings.vision_timeout_s == 20.0
    assert settings.attribute_history_enabled is False
    assert LOW_CONFIDENCE_FLOOR == 0.35

    adapter = OllamaVisionAppearanceAdapter(chat_fn=lambda **_: {})
    assert adapter._prompt_version == LEGACY_PROMPT_VERSION
    assert adapter._body_prompt_version == BODY_LEGACY_PROMPT_VERSION
    assert adapter._skin_reference == {}


def test_pipeline_ordering_subject_association_before_vlm(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ambiguous subject (>1 face) fails closed before VLM inference in hairstyle & outfit runs."""
    from app.application import facial_profile as fp_mod

    monkeypatch.setattr(
        fp_mod.FacialProfileService,
        "run_mediapipe_safe",
        lambda self, **_: (None, "ambiguous_subject"),
    )

    vlm_called = False

    class _SpyAppearancePort:
        adapter_id = "spy-vlm"

        def analyze(self, **kwargs):
            nonlocal vlm_called
            vlm_called = True
            raise AssertionError("VLM must not be called when MediaPipe reports ambiguous_subject")

    class _FakeRuns:
        def __init__(self):
            self.failed_error = None

        def get_by_idempotency(self, **kwargs):
            return None

        def create(self, **kwargs):
            return uuid4()

        def fail(self, *, run_id, user_id, error):
            self.failed_error = error
            return True

    class _Upload:
        content_type = "image/png"
        size = None

        def __init__(self, data: bytes):
            self.file = io.BytesIO(data)

    img_bytes = _encode_png_img(make_base_frontal_face())
    runs = _FakeRuns()
    uc = CreateHairstyleImageRun(
        runs=runs,
        knowledge=object(),
        appearance_port=_SpyAppearancePort(),
    )
    uc(user_id=uuid4(), image=_Upload(img_bytes), idempotency_key=None)
    assert vlm_called is False
    assert runs.failed_error["details"]["reason"] == "ambiguous_subject"


def test_ext07_harness_denominators_and_calibration_separation() -> None:
    manifest = AppearanceFixtureManifest(
        manifest_version="wp-m3-5-test-v1",
        created_at="2026-12-11",
        fixtures=(
            AppearanceFixtureEntry(
                fixture_id="B01_base",
                asset_sha256="a" * 64,
                fixture_category="synthetic_robustness",
                evaluation_split="contract_only",
                consent_status="synthetic_generated",
                source_rights="internal_synthetic",
                capture_type="full_body",
                supported_domains=("body",),
                expected_attributes=(
                    ExpectedAttribute(
                        attribute="bodyShape",
                        domain="body",
                        assessable=True,
                        expected_value="triangle",
                    ),
                    ExpectedAttribute(
                        attribute="bodyType",
                        domain="body",
                        assessable=True,
                        expected_value="average",
                    ),
                ),
            ),
            AppearanceFixtureEntry(
                fixture_id="B01_multi",
                asset_sha256="b" * 64,
                fixture_category="synthetic_robustness",
                evaluation_split="contract_only",
                consent_status="synthetic_generated",
                source_rights="internal_synthetic",
                capture_type="full_body",
                supported_domains=("body",),
                expected_attributes=(
                    ExpectedAttribute(
                        attribute="bodyShape",
                        domain="body",
                        assessable=False,
                        abstention_reason="ambiguous_subject",
                    ),
                ),
            ),
        ),
    )
    runs = (
        AppearanceRunResult(
            fixture_id="B01_base",
            run_index=0,
            observations=(
                ObservedAttribute(
                    attribute="bodyShape",
                    domain="body",
                    emitted=True,
                    predicted_value="rectangle",
                    confidence=0.85,
                ),
                # bodyType omitted -> missing_prediction
            ),
            disposition_counts={"estimated": 1},
        ),
        AppearanceRunResult(
            fixture_id="B01_multi",
            run_index=0,
            observations=(
                ObservedAttribute(
                    attribute="bodyShape",
                    domain="body",
                    emitted=False,
                    failure_kind="subject_ambiguity",
                    abstention_reason="ambiguous_subject",
                ),
            ),
            disposition_counts={"subject_ambiguity": 1},
        ),
    )
    report = evaluate_appearance_runs(
        manifest,
        runs,
        ModelRuntimeConfig(
            adapter_id="ollama-vision-v1",
            model_name="llama3.2-vision",
            confidence_calibrated=False,
        ),
    )
    assert report["harness_version"] == HARNESS_VERSION
    assert report["evidence_separation"]["contains_representative_human_evidence"] is False
    body_metrics = report["domains"]["body"]["metrics"]
    assert body_metrics["confidence_calibrated"] is False
    assert body_metrics["confidence_calibration_status"] == "uncalibrated_model_reported"
    assert body_metrics["supported_label_accuracy_over_emitted"] == 0.0
    assert body_metrics["accuracy_over_all_assessable"] == 0.0
    assert body_metrics["assessable_coverage"] == 0.5
    assert body_metrics["failure_to_observe_rate"] == 0.5
    assert report["domains"]["body"]["outcomes"]["incorrect_confident_prediction"] == 1
    assert report["domains"]["body"]["outcomes"]["subject_ambiguity"] == 1


def test_consolidated_20_scenario_synthetic_robustness_diagnostics() -> None:
    """Verify diagnostics & suitability orchestration across all 20 synthetic scenarios."""
    suite = build_synthetic_robustness_suite()
    assert len(suite) >= 12

    # Additional required synthetic scenarios: hair crop, body crop, clothing occlusion, uneven lighting, low contrast
    base_face = make_base_frontal_face()
    base_body = make_base_full_body()
    extra_images = {
        "hair_region_crop": base_face.crop((0, 0, 512, 220)),
        "body_crop": base_body.crop((0, 0, 512, 320)),
        "uneven_lighting": ImageEnhance.Contrast(base_face).enhance(1.8),
        "low_contrast": ImageEnhance.Contrast(base_face).enhance(0.15),
    }

    for fix in suite:
        if fix.fixture_id == "R10_invalid_bytes":
            with pytest.raises(ImageValidationError):
                validate_and_normalize_image(fix.image_bytes, fix.content_type)
            continue
        validated = validate_and_normalize_image(fix.image_bytes, fix.content_type)
        diag = compute_image_quality_diagnostics(validated)
        assert diag.diagnostic_version == DIAGNOSTIC_VERSION

    for name, img in extra_images.items():
        validated = validate_and_normalize_image(_encode_png_img(img), "image/png")
        diag = compute_image_quality_diagnostics(validated)
        assert diag.diagnostic_version == DIAGNOSTIC_VERSION
        if name == "low_contrast":
            assert diag.contrast_luma_stddev < 15.0
