"""Shared image validation and evidence-preserving normalization (WP-M3-1b).

Unifies basic image safety validation and normalization across appearance
analysis workflows (Outfit/Initial Scan, Hairstyle, Body Appearance, and Garment
Extraction) without applying garment-specific cropping or appearance-altering
filters.
"""

from __future__ import annotations

from dataclasses import dataclass
import io
import warnings
from typing import Any

from PIL import Image, ImageFile, ImageOps

from app.api.errors import validation
from app.application.media import read_image_bytes

ALLOWED_IMAGE_MIME_TYPES = frozenset({"image/jpeg", "image/png", "image/webp"})
MAX_IMAGE_BYTES = 20 * 1024 * 1024  # 20 MB
MAX_INPUT_PIXELS = 12_000_000       # 12 MP
MAX_INPUT_EDGE = 4096               # 4096 px
VLM_MAX_EDGE = 1920                 # 1920 px (aspect-ratio-preserving downscale)
PREPROCESSING_VERSION = "appearance-preprocess-v1"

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
