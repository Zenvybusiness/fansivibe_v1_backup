"""Bounded local image handling for curated visual references."""

from hashlib import sha256
from io import BytesIO
from pathlib import Path, PurePosixPath
import re
import stat
from typing import Literal

from PIL import Image, ImageOps
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.config.image import MAX_OUTPUT_IMAGE_PIXELS

MAX_BYTES = 20 * 1024 * 1024
ImageFormat = Literal["PNG", "JPEG", "WEBP"]
SUFFIXES = {"PNG": {".png"}, "JPEG": {".jpg", ".jpeg"}, "WEBP": {".webp"}}


class VisualError(ValueError):
    pass


class ManifestModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


def _key_parts(key: str) -> list[str]:
    parts = key.split("/")
    if any(
        not re.fullmatch(r"[a-zA-Z0-9_-]+(?:\.[a-zA-Z0-9_-]+)*", part)
        or part.split(".")[0].upper() in {
            "CON", "PRN", "AUX", "NUL",
            *(f"COM{i}" for i in range(10)), *(f"LPT{i}" for i in range(10)),
        }
        for part in parts
    ):
        raise VisualError(f"Unsafe media key: {key!r}")
    return parts


class ImageFile(ManifestModel):
    key: str
    format: ImageFormat
    width: int = Field(gt=0, le=MAX_OUTPUT_IMAGE_PIXELS)
    height: int = Field(gt=0, le=MAX_OUTPUT_IMAGE_PIXELS)
    bytes: int = Field(gt=0, le=MAX_BYTES)
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")

    @field_validator("key")
    @classmethod
    def portable_key(cls, value: str) -> str:
        _key_parts(value)
        return value


def local_path(root: Path, key: str) -> Path:
    """Resolve a portable key within a private, operator-controlled root."""
    parts = _key_parts(key)
    root = root.resolve(strict=True)
    path = root
    for part in parts:
        path /= part
        if path.is_symlink() or path.is_junction():
            raise VisualError(f"Linked media path: {key!r}")
    if not path.resolve().is_relative_to(root):
        raise VisualError(f"Unsafe media key: {key!r}")
    return path


def _decode(data: bytes, key: str) -> tuple[ImageFile, Image.Image]:
    if not 0 < len(data) <= MAX_BYTES:
        raise VisualError("Image exceeds byte limits or is empty")
    try:
        with Image.open(BytesIO(data)) as image:
            image_format = image.format
            if image_format not in SUFFIXES or PurePosixPath(key).suffix.lower() not in SUFFIXES[image_format]:
                raise VisualError(f"Unsupported image format or extension: {key}")
            if image.width * image.height > MAX_OUTPUT_IMAGE_PIXELS:
                raise VisualError(f"Image exceeds pixel limit: {key}")
            if getattr(image, "n_frames", 1) != 1:
                raise VisualError(f"Animated images are unsupported: {key}")
            image.verify()
        with Image.open(BytesIO(data)) as image:
            image.load()
            oriented = ImageOps.exif_transpose(image)
            return ImageFile(
                key=key, format=image_format, width=oriented.width, height=oriented.height,
                bytes=len(data), sha256=sha256(data).hexdigest(),
            ), oriented
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise VisualError(f"Cannot decode image: {key}") from exc


def _read(path: Path) -> bytes:
    try:
        if not stat.S_ISREG(path.stat().st_mode):
            raise VisualError(f"Image must be a regular file: {path.name}")
        with path.open("rb") as stream:
            return stream.read(MAX_BYTES + 1)
    except OSError as exc:
        raise VisualError(f"Cannot read image: {path.name}") from exc


def inspect_local(root: Path, key: str) -> ImageFile:
    return _decode(_read(local_path(root, key)), key)[0]


def _write_new(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        stream = path.open("xb")
    except FileExistsError as exc:
        raise VisualError(f"Media already exists: {path.name}") from exc
    try:
        with stream:
            stream.write(data)
    except OSError:
        path.unlink(missing_ok=True)
        raise


def import_local_image(source: Path, root: Path, set_id: str, filename: str) -> ImageFile:
    """Copy original bytes under a set-specific origin key without overwriting."""
    if "/" in set_id or "/" in filename:
        raise VisualError("Set ID and filename must be single path components")
    key = f"{set_id}/originals/{filename}"
    target = local_path(root, key)
    data = _read(source)
    result, _ = _decode(data, source.name)
    if target.suffix.lower() not in SUFFIXES[result.format]:
        raise VisualError(f"Unsupported destination extension: {key}")
    _write_new(target, data)
    return result.model_copy(update={"key": key})


def optimize_webp(
    root: Path, source_key: str, output_key: str, *,
    max_dimensions: tuple[int, int] = (1024, 1280),
    quality: int = 90, target_bytes: int = 150_000,
    preserve_webp: bool = True,
) -> ImageFile:
    """Fit without upscaling. Try a bounded quality range before exceeding the soft target."""
    if min(max_dimensions) < 1 or not 1 <= quality <= 100 or target_bytes < 1:
        raise VisualError("Invalid optimization settings")
    target = local_path(root, output_key)
    if target.suffix.lower() != ".webp":
        raise VisualError("Optimization requires a WebP output")
    source = _read(local_path(root, source_key))
    info, image = _decode(source, source_key)
    if (
        preserve_webp and info.format == "WEBP" and info.bytes <= target_bytes
        and info.width <= max_dimensions[0] and info.height <= max_dimensions[1]
    ):
        output = source
    else:
        image.thumbnail(max_dimensions, Image.Resampling.LANCZOS)
        image = image.convert("RGBA" if "A" in image.getbands() or "transparency" in image.info else "RGB")
        for candidate in range(quality, max(1, quality - 15) - 1, -5):
            buffer = BytesIO()
            image.save(buffer, format="WEBP", quality=candidate, method=6)
            output = buffer.getvalue()
            if len(output) <= target_bytes:
                break
    result, _ = _decode(output, output_key)
    _write_new(target, output)
    return result
