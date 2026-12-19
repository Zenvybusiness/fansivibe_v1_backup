"""Shared image validation and evidence-preserving normalization (WP-M3-1b).

Unifies basic image safety validation and normalization across appearance
analysis workflows (Outfit/Initial Scan, Hairstyle, Body Appearance, and Garment
Extraction) without applying garment-specific cropping or appearance-altering
filters.
"""

from __future__ import annotations

from dataclasses import dataclass
import io
import math
import warnings
from typing import Any

from PIL import Image, ImageFile, ImageFilter, ImageOps, ImageStat

from app.api.errors import validation
from app.application.media import read_image_bytes

ALLOWED_IMAGE_MIME_TYPES = frozenset({"image/jpeg", "image/png", "image/webp"})
MAX_IMAGE_BYTES = 20 * 1024 * 1024  # 20 MB
MAX_INPUT_PIXELS = 12_000_000       # 12 MP
MAX_INPUT_EDGE = 4096               # 4096 px
VLM_MAX_EDGE = 1920                 # 1920 px (aspect-ratio-preserving downscale)
PREPROCESSING_VERSION = "appearance-preprocess-v1"
DIAGNOSTIC_VERSION = "image-quality-diagnostics-v1"

_EXPECTED_PIL_FORMAT = {
    "image/jpeg": "JPEG",
    "image/png": "PNG",
    "image/webp": "WEBP",
}


class ImageValidationError(Exception):
    """Raised when uploaded image bytes fail safety or format validation."""

    def __init__(
        self,
        message: str,
        *,
        reason: str = "invalid_image",
        is_signature_error: bool = False,
    ) -> None:
        super().__init__(message)
        self.reason = reason
        self.is_signature_error = is_signature_error


@dataclass(frozen=True)
class ValidatedImage:
    """Validated, EXIF-transposed, metadata-stripped image with explicit dimension provenance."""

    pil_image: Image.Image
    vlm_bytes: bytes
    rgb_bytes: bytes
    original_format: str
    original_mode: str
    normalized_mode: str
    original_width: int
    original_height: int
    oriented_width: int
    oriented_height: int
    processed_width: int
    processed_height: int
    had_alpha: bool
    exif_transposed: bool
    was_resized_for_vlm: bool
    preprocessing_version: str = PREPROCESSING_VERSION

    @property
    def width(self) -> int:
        return self.oriented_width

    @property
    def height(self) -> int:
        return self.oriented_height


def detect_magic_mime(raw_bytes: bytes) -> str | None:
    """Detect real image MIME type from magic bytes."""
    if len(raw_bytes) < 12:
        return None
    if raw_bytes[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if raw_bytes[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if raw_bytes[:4] == b"RIFF" and raw_bytes[8:12] == b"WEBP":
        return "image/webp"
    return None


def _to_opaque_rgb(img: Image.Image) -> Image.Image:
    """Convert RGBA/RGB image to RGB without color-grading or beautification."""
    if img.mode == "RGBA":
        bg = Image.new("RGB", img.size, (245, 245, 245))
        bg.paste(img, mask=img.split()[3])
        return bg
    if img.mode != "RGB":
        return img.convert("RGB")
    return img


def validate_and_normalize_image(
    raw_bytes: bytes,
    content_type: str | None,
    *,
    max_file_bytes: int = MAX_IMAGE_BYTES,
    max_pixels: int = MAX_INPUT_PIXELS,
    max_edge: int = MAX_INPUT_EDGE,
    vlm_max_edge: int = VLM_MAX_EDGE,
    allowed_mime_types: frozenset[str] = ALLOWED_IMAGE_MIME_TYPES,
    error_cls: type[ImageValidationError] = ImageValidationError,
) -> ValidatedImage:
    """Validate uploaded bytes, verify signature/bounds, transpose EXIF, and strip metadata.

    Preserves aspect ratio and full frame (no cropping, no beautification,
    no automatic color correction).
    """
    if not raw_bytes:
        raise error_cls(
            "Image payload is empty.",
            reason="invalid_image",
            is_signature_error=True,
        )
    if len(raw_bytes) > max_file_bytes:
        raise error_cls(
            f"Image too large ({len(raw_bytes)} bytes), max {max_file_bytes // (1024 * 1024)} MB.",
            reason="oversized_image",
            is_signature_error=True,
        )
    if content_type not in allowed_mime_types:
        raise error_cls(
            "Unsupported media type, must be JPEG, PNG or WebP.",
            reason="unsupported_format",
            is_signature_error=True,
        )

    detected_mime = detect_magic_mime(raw_bytes)
    if detected_mime is None or detected_mime != content_type:
        raise error_cls(
            "Image file signature is invalid or does not match declared media type.",
            reason="invalid_image",
            is_signature_error=True,
        )

    prev_max = Image.MAX_IMAGE_PIXELS
    prev_trunc = ImageFile.LOAD_TRUNCATED_IMAGES
    try:
        Image.MAX_IMAGE_PIXELS = max_pixels
        ImageFile.LOAD_TRUNCATED_IMAGES = False
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(raw_bytes)) as img:
                fmt = (img.format or "").upper()
                expected_fmt = _EXPECTED_PIL_FORMAT[content_type]
                if fmt != expected_fmt:
                    raise error_cls(
                        f"Decoded format {fmt or 'unknown'} does not match {content_type}.",
                        reason="invalid_image",
                    )
                orig_w, orig_h = img.size
                if orig_w <= 0 or orig_h <= 0:
                    raise error_cls(
                        "Image has invalid zero dimensions.",
                        reason="invalid_image",
                    )
                if orig_w * orig_h > max_pixels or orig_w > max_edge or orig_h > max_edge:
                    raise error_cls(
                        f"Image dimensions {orig_w}x{orig_h} exceed safety bounds (12MP, 4096px).",
                        reason="oversized_image",
                    )
                orig_mode = img.mode
                img.load()

                exif_orientation = None
                try:
                    exif_orientation = img.getexif().get(274)
                except Exception:
                    exif_orientation = None

                try:
                    transposed = ImageOps.exif_transpose(img)
                except Exception:
                    transposed = img.copy()

                exif_transposed = bool(
                    exif_orientation is not None and exif_orientation != 1
                )
                oriented_w, oriented_h = transposed.size
                if (
                    oriented_w <= 0
                    or oriented_h <= 0
                    or oriented_w * oriented_h > max_pixels
                    or oriented_w > max_edge
                    or oriented_h > max_edge
                ):
                    raise error_cls(
                        f"Oriented image dimensions {oriented_w}x{oriented_h} exceed safety bounds.",
                        reason="oversized_image",
                    )

                had_alpha = transposed.mode in ("RGBA", "LA") or (
                    transposed.mode == "P" and "transparency" in transposed.info
                )
                if had_alpha:
                    normalized = transposed.convert("RGBA")
                else:
                    normalized = transposed.convert("RGB")
                normalized.info = {}

                rgb_img = _to_opaque_rgb(normalized)
                rgb_buf = io.BytesIO()
                rgb_img.save(rgb_buf, format="PNG")

                vlm_img = normalized.copy()
                was_resized_for_vlm = max(vlm_img.size) > vlm_max_edge
                if was_resized_for_vlm:
                    vlm_img.thumbnail((vlm_max_edge, vlm_max_edge), Image.Resampling.LANCZOS)

                processed_w, processed_h = vlm_img.size
                vlm_rgb = _to_opaque_rgb(vlm_img)
                vlm_buf = io.BytesIO()
                vlm_rgb.save(vlm_buf, format="JPEG", quality=88)

                return ValidatedImage(
                    pil_image=normalized,
                    vlm_bytes=vlm_buf.getvalue(),
                    rgb_bytes=rgb_buf.getvalue(),
                    original_format=fmt,
                    original_mode=orig_mode,
                    normalized_mode=normalized.mode,
                    original_width=orig_w,
                    original_height=orig_h,
                    oriented_width=oriented_w,
                    oriented_height=oriented_h,
                    processed_width=processed_w,
                    processed_height=processed_h,
                    had_alpha=had_alpha,
                    exif_transposed=exif_transposed,
                    was_resized_for_vlm=was_resized_for_vlm,
                    preprocessing_version=PREPROCESSING_VERSION,
                )
    except error_cls:
        raise
    except Image.DecompressionBombError as exc:
        raise error_cls(
            "Image exceeds decompression pixel safety limit.",
            reason="oversized_image",
        ) from exc
    except Image.DecompressionBombWarning as exc:
        raise error_cls(
            "Image exceeds decompression pixel safety limit.",
            reason="oversized_image",
        ) from exc
    except Exception as exc:
        raise error_cls(
            "Image file is corrupt or unreadable.",
            reason="invalid_image",
        ) from exc
    finally:
        Image.MAX_IMAGE_PIXELS = prev_max
        ImageFile.LOAD_TRUNCATED_IMAGES = prev_trunc


def validate_upload_metadata(image: Any, *, max_file_bytes: int = MAX_IMAGE_BYTES) -> str:
    """Validate UploadFile declared content_type and size before reading bytes."""
    content_type = getattr(image, "content_type", None)
    if content_type not in ALLOWED_IMAGE_MIME_TYPES:
        raise validation(
            [{"field": "image", "error": "unsupported media type, must be JPEG, PNG or WebP"}]
        )
    size_bytes = getattr(image, "size", None)
    if size_bytes is not None and size_bytes > max_file_bytes:
        raise validation(
            [
                {
                    "field": "image",
                    "error": f"image too large ({size_bytes} bytes), max {max_file_bytes // (1024 * 1024)} MB",
                }
            ]
        )
    return content_type


def validate_and_normalize_upload(
    image: Any,
    *,
    max_file_bytes: int = MAX_IMAGE_BYTES,
) -> tuple[bytes, ValidatedImage]:
    """Validate an uploaded image consistently for authenticated and ephemeral paths."""
    content_type = validate_upload_metadata(image, max_file_bytes=max_file_bytes)
    content = read_image_bytes(image)
    try:
        normalized = validate_and_normalize_image(
            content, content_type, max_file_bytes=max_file_bytes
        )
    except ImageValidationError as exc:
        raise validation([{"field": "image", "error": exc.reason}]) from exc
    return content, normalized


_LAPLACIAN_KERNEL = ImageFilter.Kernel(
    (3, 3),
    (0, 1, 0, 1, -4, 1, 0, 1, 0),
    scale=1,
    offset=128,
)


@dataclass(frozen=True)
class ImageQualityDiagnostics:
    """Versioned, deterministic, non-authoritative image-quality measurements.

    Measures pixel-level properties without assigning uncalibrated human
    appearance suitability meanings (e.g., blur variance is a diagnostic, not
    proof that hair type is assessable).
    """

    diagnostic_version: str
    preprocessing_version: str
    original_width: int
    original_height: int
    oriented_width: int
    oriented_height: int
    processed_width: int
    processed_height: int
    megapixels: float
    min_edge_px: int
    max_edge_px: int
    aspect_ratio: float
    exif_transposed: bool
    was_resized_for_vlm: bool
    blur_laplacian_var: float
    mean_luminance_0_255: float
    contrast_luma_stddev: float
    underexposed_fraction: float
    overexposed_fraction: float
    illumination_imbalance_0_255: float
    is_blank_or_uniform: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "diagnostic_version": self.diagnostic_version,
            "preprocessing_version": self.preprocessing_version,
            "original_width": self.original_width,
            "original_height": self.original_height,
            "oriented_width": self.oriented_width,
            "oriented_height": self.oriented_height,
            "processed_width": self.processed_width,
            "processed_height": self.processed_height,
            "megapixels": self.megapixels,
            "min_edge_px": self.min_edge_px,
            "max_edge_px": self.max_edge_px,
            "aspect_ratio": self.aspect_ratio,
            "exif_transposed": self.exif_transposed,
            "was_resized_for_vlm": self.was_resized_for_vlm,
            "blur_laplacian_var": self.blur_laplacian_var,
            "mean_luminance_0_255": self.mean_luminance_0_255,
            "contrast_luma_stddev": self.contrast_luma_stddev,
            "underexposed_fraction": self.underexposed_fraction,
            "overexposed_fraction": self.overexposed_fraction,
            "illumination_imbalance_0_255": self.illumination_imbalance_0_255,
            "is_blank_or_uniform": self.is_blank_or_uniform,
        }


def compute_image_quality_diagnostics(validated: ValidatedImage) -> ImageQualityDiagnostics:
    """Compute deterministic pixel-level quality diagnostics on a ValidatedImage."""
    rgb = _to_opaque_rgb(validated.pil_image)
    gray = rgb.convert("L")
    w, h = gray.size
    total_px = max(1, w * h)

    stat = ImageStat.Stat(gray)
    mean_luma = float(stat.mean[0]) if stat.mean else 0.0
    stddev_luma = float(stat.stddev[0]) if stat.stddev else 0.0

    hist = gray.histogram()
    under_frac = sum(hist[:26]) / total_px
    over_frac = sum(hist[230:256]) / total_px

    if w >= 3 and h >= 3:
        lap = gray.filter(_LAPLACIAN_KERNEL)
        blur_var = float(ImageStat.Stat(lap).var[0])
    else:
        blur_var = 0.0

    if w >= 2 and h >= 2:
        mw, mh = w // 2, h // 2
        quad_means = [
            ImageStat.Stat(gray.crop((0, 0, mw, mh))).mean[0],
            ImageStat.Stat(gray.crop((mw, 0, w, mh))).mean[0],
            ImageStat.Stat(gray.crop((0, mh, mw, h))).mean[0],
            ImageStat.Stat(gray.crop((mw, mh, w, h))).mean[0],
        ]
        imbalance = float(max(quad_means) - min(quad_means))
    else:
        imbalance = 0.0

    aspect = round(validated.oriented_width / validated.oriented_height, 4) if validated.oriented_height > 0 else 0.0
    if not math.isfinite(blur_var):
        blur_var = 0.0

    return ImageQualityDiagnostics(
        diagnostic_version=DIAGNOSTIC_VERSION,
        preprocessing_version=validated.preprocessing_version,
        original_width=validated.original_width,
        original_height=validated.original_height,
        oriented_width=validated.oriented_width,
        oriented_height=validated.oriented_height,
        processed_width=validated.processed_width,
        processed_height=validated.processed_height,
        megapixels=round((validated.oriented_width * validated.oriented_height) / 1_000_000, 4),
        min_edge_px=min(validated.oriented_width, validated.oriented_height),
        max_edge_px=max(validated.oriented_width, validated.oriented_height),
        aspect_ratio=aspect,
        exif_transposed=validated.exif_transposed,
        was_resized_for_vlm=validated.was_resized_for_vlm,
        blur_laplacian_var=round(blur_var, 4),
        mean_luminance_0_255=round(mean_luma, 4),
        contrast_luma_stddev=round(stddev_luma, 4),
        underexposed_fraction=round(under_frac, 4),
        overexposed_fraction=round(over_frac, 4),
        illumination_imbalance_0_255=round(imbalance, 4),
        is_blank_or_uniform=stddev_luma < 1.0,
    )
