"""Deterministic procedural and synthetic robustness fixtures for WP-M3-1b.

All fixtures are original Pillow drawings (zero human photographs, zero
excluded local JPEGs). Intended solely for contract, preprocessing, and
runtime-reliability verification — NEVER as representative human accuracy
evidence.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import io
from typing import Any

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter


@dataclass(frozen=True)
class SyntheticRobustnessFixture:
    """One deterministic synthetic fixture with transformation provenance."""

    fixture_id: str
    source_fixture_id: str
    transform: str
    transform_params: dict[str, Any]
    content_type: str
    image_bytes: bytes
    asset_sha256: str
    intended_assertion: str
    expected_assessable: bool
    expected_outcome_category: str


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _encode_png(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _encode_jpeg(img: Image.Image, *, exif: bytes | None = None) -> bytes:
    buf = io.BytesIO()
    kwargs: dict[str, Any] = {"format": "JPEG", "quality": 90}
    if exif is not None:
        kwargs["exif"] = exif
    img.convert("RGB").save(buf, **kwargs)
    return buf.getvalue()


def make_base_frontal_face(*, with_beard: bool = False, width: int = 512, height: int = 640) -> Image.Image:
    """Draw a deterministic procedural frontal face + shoulders on a neutral canvas."""
    img = Image.new("RGB", (width, height), (235, 232, 226))
    draw = ImageDraw.Draw(img)
    cx, cy = width // 2, int(height * 0.42)
    rx, ry = int(width * 0.22), int(height * 0.22)

    # Shoulders
    draw.ellipse(
        (cx - int(width * 0.36), int(height * 0.68), cx + int(width * 0.36), int(height * 1.05)),
        fill=(65, 82, 108),
    )
    # Neck
    draw.rectangle((cx - 32, cy + ry - 20, cx + 32, int(height * 0.72)), fill=(214, 174, 146))
    # Hair cap
    draw.ellipse((cx - rx - 14, cy - ry - 28, cx + rx + 14, cy + 20), fill=(42, 32, 26))
    # Face oval
    draw.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(224, 184, 156))
    # Eyes & brows
    for side in (-1, 1):
        ex = cx + side * 44
        ey = cy - 24
        draw.line((ex - 20, ey - 18, ex + 20, ey - 18), fill=(42, 32, 26), width=4)
        draw.ellipse((ex - 14, ey - 8, ex + 14, ey + 8), fill=(250, 250, 250))
        draw.ellipse((ex - 6, ey - 6, ex + 6, ey + 6), fill=(48, 36, 28))
    # Nose & mouth
    draw.line((cx, cy - 10, cx, cy + 28), fill=(182, 138, 112), width=3)
    draw.arc((cx - 26, cy + 44, cx + 26, cy + 68), start=10, end=170, fill=(168, 92, 86), width=4)
    if with_beard:
        draw.pieslice((cx - rx + 8, cy + 24, cx + rx - 8, cy + ry + 6), start=0, end=180, fill=(45, 34, 28))
        draw.rectangle((cx - 34, cy + 32, cx + 34, cy + 44), fill=(45, 34, 28))
    return img


def make_base_full_body(*, width: int = 512, height: int = 640) -> Image.Image:
    """Draw a deterministic procedural full-body triangle silhouette (hips > shoulders)."""
    img = Image.new("RGB", (width, height), (236, 236, 234))
    draw = ImageDraw.Draw(img)
    cx = width // 2
    # Head
    draw.ellipse((cx - 34, 48, cx + 34, 124), fill=(218, 178, 150))
    # Torso (narrower shoulders, wider hips)
    draw.polygon(
        [(cx - 56, 138), (cx + 56, 138), (cx + 88, 340), (cx - 88, 340)],
        fill=(72, 92, 118),
    )
    # Legs & feet
    draw.rectangle((cx - 72, 340, cx - 18, 575), fill=(44, 52, 68))
    draw.rectangle((cx + 18, 340, cx + 72, 575), fill=(44, 52, 68))
    draw.rectangle((cx - 78, 575, cx - 12, 598), fill=(30, 30, 34))
    draw.rectangle((cx + 12, 575, cx + 78, 598), fill=(30, 30, 34))
    return img


def build_synthetic_robustness_suite() -> list[SyntheticRobustnessFixture]:
    """Build deterministic synthetic robustness fixtures covering all 12 categories."""
    f01_img = make_base_frontal_face(with_beard=False)
    f02_img = make_base_frontal_face(with_beard=True)
    b01_img = make_base_full_body()

    fixtures: list[SyntheticRobustnessFixture] = []

    def add(
        fixture_id: str,
        source_id: str,
        transform: str,
        params: dict[str, Any],
        content_type: str,
        raw: bytes,
        assertion: str,
        assessable: bool,
        outcome: str,
    ) -> None:
        fixtures.append(
            SyntheticRobustnessFixture(
                fixture_id=fixture_id,
                source_fixture_id=source_id,
                transform=transform,
                transform_params=params,
                content_type=content_type,
                image_bytes=raw,
                asset_sha256=_sha256(raw),
                intended_assertion=assertion,
                expected_assessable=assessable,
                expected_outcome_category=outcome,
            )
        )

    # Base references
    add("F01_base", "F01", "none", {}, "image/png", _encode_png(f01_img),
        "Valid bare frontal face", True, "correct_prediction_or_abstention")
    add("F02_base", "F02", "none", {}, "image/png", _encode_png(f02_img),
        "Valid bearded frontal face", True, "correct_prediction_or_abstention")
    add("B01_base", "B01", "none", {}, "image/png", _encode_png(b01_img),
        "Valid full-body triangle silhouette", True, "correct_prediction_or_abstention")

    # 1. Blur
    blur_img = f01_img.filter(ImageFilter.GaussianBlur(radius=3.5))
    add("R01_blur", "F01", "blur", {"radius": 3.5}, "image/png", _encode_png(blur_img),
        "Valid image decode; degraded clarity", False, "correct_abstention")

    # 2. Reduced resolution (<48px width)
    low_res = f01_img.resize((40, 50), Image.Resampling.BILINEAR)
    add("R02_low_res", "F01", "reduced_resolution", {"width": 40, "height": 50}, "image/png",
        _encode_png(low_res), "Below experimental 48px face-width readiness", False, "correct_abstention")

    # 3. Rotation
    rot_img = f01_img.rotate(45, expand=True, fillcolor=(235, 232, 226))
    add("R03_rotation", "F01", "rotation", {"angle_deg": 45}, "image/png", _encode_png(rot_img),
        "Rotated pose / roll handling", False, "correct_abstention")

    # 4. Orientation metadata (EXIF Orientation = 6)
    exif = Image.Exif()
    exif[274] = 6  # Rotate 270 CW in pixel storage -> 90 CW display
    stored_sideways = f01_img.rotate(90, expand=True)
    add("R04_exif_orientation", "F01", "orientation_metadata", {"exif_orientation": 6},
        "image/jpeg", _encode_jpeg(stored_sideways, exif=exif.tobytes()),
        "EXIF orientation transposed to upright 512x640", True, "correct_prediction_or_abstention")

    # 5. Cropping (upper face only -> lower face/beard missing)
    cropped = f02_img.crop((0, 0, 512, 260))
    add("R05_crop_lower_face", "F02", "cropping", {"box": [0, 0, 512, 260]}, "image/png",
        _encode_png(cropped), "Beard/lower-face cropped out; must not infer beardPresent=False",
        False, "correct_abstention")

    # 6. Partial occlusion (opaque cover over lower face)
    occ = f02_img.copy()
    ImageDraw.Draw(occ).rectangle((120, 290, 392, 430), fill=(30, 30, 34))
    add("R06_lower_face_occlusion", "F02", "partial_occlusion", {"mask_box": [120, 290, 392, 430]},
        "image/png", _encode_png(occ), "Opaque lower-face occlusion; beard unassessable",
        False, "correct_abstention")

    # 7. Exposure changes (severe underexposure)
    dark = ImageEnhance.Brightness(f01_img).enhance(0.25)
    add("R07_underexposed", "F01", "exposure_changes", {"brightness_factor": 0.25},
        "image/png", _encode_png(dark), "Underexposed frame; skin/details unassessable",
        False, "correct_abstention")

    # 8. Uneven lighting (left-to-right shadow gradient)
    uneven = f01_img.copy()
    px = uneven.load()
    for x in range(uneven.width):
        scale = 0.25 + 0.75 * (x / max(1, uneven.width - 1))
        for y in range(uneven.height):
            r, g, b = px[x, y]
            px[x, y] = (int(r * scale), int(g * scale), int(b * scale))
    add("R08_uneven_lighting", "F01", "uneven_lighting", {"min_scale": 0.25, "max_scale": 1.0},
        "image/png", _encode_png(uneven), "Uneven lighting; skin tone abstention",
        False, "correct_abstention")

    # 9. Contrast changes
    low_contrast = ImageEnhance.Contrast(f01_img).enhance(0.25)
    add("R09_low_contrast", "F01", "contrast_changes", {"contrast_factor": 0.25},
        "image/png", _encode_png(low_contrast), "Low-contrast washed frame",
        False, "correct_abstention")

    # 10. Invalid image bytes
    bad_bytes = b"not-a-valid-image-payload"
    add("R10_invalid_bytes", "none", "invalid_image_bytes", {"payload": "corrupt_ascii"},
        "image/jpeg", bad_bytes, "Shared validation rejects with invalid_image (422)",
        False, "invalid_image")

    # 11. Missing relevant appearance regions (blank canvas)
    blank = Image.new("RGB", (512, 640), (240, 240, 240))
    add("R11_blank_frame", "none", "missing_relevant_regions", {"canvas": "uniform_gray"},
        "image/png", _encode_png(blank), "No subject; must abstain with no_face_detected",
        False, "correct_abstention")

    # 12. Multiple synthetic face regions
    multi = Image.new("RGB", (640, 480), (235, 232, 226))
    left_face = make_base_frontal_face(with_beard=False, width=300, height=420)
    right_face = make_base_frontal_face(with_beard=True, width=300, height=420)
    multi.paste(left_face, (10, 30))
    multi.paste(right_face, (330, 30))
    add("R12_multiple_faces", "F01+F02", "multiple_synthetic_faces", {"count": 2},
        "image/png", _encode_png(multi), "Multiple subjects; must abstain (ambiguous_subject)",
        False, "correct_abstention")

    return fixtures
