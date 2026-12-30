"""Split a generated 2x2 appearance sheet into validated draft view assets."""

from __future__ import annotations

import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
from typing import Any

from PIL import Image, ImageOps

from app.data.ffo.visual_assets import ImageFile, inspect_local, local_path, optimize_webp


VIEWS = (("front", 0, 0), ("back", 1, 0), ("left", 0, 1), ("right", 1, 1))
MAX_SOURCE_PIXELS = 16_000_000


def _load_sheet(path: Path) -> Image.Image:
    try:
        with Image.open(path) as source:
            if getattr(source, "n_frames", 1) != 1:
                raise ValueError("Animated sheets are unsupported")
            source.load()
            image = ImageOps.exif_transpose(source).convert("RGB")
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError(f"Cannot decode reference sheet: {path.name}") from exc
    width, height = image.size
    if width != height or width % 2 or width * height > MAX_SOURCE_PIXELS or width < 1024:
        raise ValueError("Reference sheet must be square, even-sized, at least 1024px, and within the pixel limit")
    return image


def _grid_crop_boxes(width: int, height: int) -> dict[str, tuple[int, int, int, int]]:
    if width != height or width % 2 or width < 1024:
        raise ValueError("Reference sheet must contain four equal square quadrants")
    half = width // 2
    pad = max(1, round(width * 0.004))
    if half <= pad * 2:
        raise ValueError("Reference sheet panels are too small")
    return {
        name: (col * half + pad, row * half + pad, (col + 1) * half - pad, (row + 1) * half - pad)
        for name, col, row in VIEWS
    }


def _copy_new(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    with source.open("rb") as src, target.open("xb") as dst:
        shutil.copyfileobj(src, dst)


def _pixel_digest(path: Path) -> str:
    with Image.open(path) as image:
        image.load()
        pixels = image.convert("RGBA")
        return hashlib.sha256(pixels.size[0].to_bytes(4, "big") + pixels.size[1].to_bytes(4, "big") + pixels.tobytes()).hexdigest()


def process_sheet(
    source: Path,
    output_dir: Path,
    *,
    canonical_id: str,
    canonical_doc_id: str,
    title: str,
    prompt: str,
    source_references: list[dict[str, str]],
    top_right_role: str = "back",
    provider: str = "Codex built-in image_gen",
    model: str = "not exposed by generation tool",
    generated_at: str | None = None,
) -> dict[str, Any]:
    if top_right_role not in ("back", "neckline"):
        raise ValueError("top_right_role must be 'back' or 'neckline'")
    if not source.is_file():
        raise ValueError("Reference sheet is missing")
    output_dir = output_dir.resolve()
    if output_dir.exists():
        raise FileExistsError(f"Draft asset directory already exists: {output_dir}")
    image = _load_sheet(source)
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir()
    try:
        master_path = output_dir / "reference_sheet.png"
        _copy_new(source, master_path)
        master = inspect_local(output_dir, "reference_sheet.png")
        boxes = _grid_crop_boxes(*image.size)
        roles = {"front": "front", "back": top_right_role, "left": "left", "right": "right"}
        processed: list[dict[str, Any]] = []
        pixel_hashes: dict[str, str] = {}

        with tempfile.TemporaryDirectory(prefix="adi03a-") as temporary:
            work = Path(temporary)
            for name, box in boxes.items():
                crop = image.crop(box)
                crop_path = work / f"{name}.png"
                crop.save(crop_path, format="PNG", optimize=True)
                source_key = f"{name}.png"
                output_key = f"{roles[name]}.webp"
                image_info = optimize_webp(
                    work, source_key, output_key,
                    max_dimensions=(1024, 1024), quality=94, target_bytes=600_000,
                    preserve_webp=False,
                )
                final_path = output_dir / output_key
                _copy_new(work / output_key, final_path)
                thumbnail = optimize_webp(
                    output_dir, output_key, f"thumbnails/{roles[name]}.webp",
                    max_dimensions=(320, 320), quality=88, target_bytes=70_000,
                )
                digest = _pixel_digest(final_path)
                if digest in pixel_hashes.values():
                    raise ValueError(f"Duplicate angle pixels detected: {name}")
                pixel_hashes[name] = digest
                processed.append({
                    "view_role": roles[name],
                    "file": image_info.model_copy(update={"key": output_key}).model_dump(),
                    "thumbnail": thumbnail.model_dump(),
                    "pixel_sha256": digest,
                })

        metadata = {
        "format": "fansivibe-adi03a-generated-reference/1",
        "canonical_id": canonical_id,
        "canonical_doc_id": canonical_doc_id,
        "style_name": title,
        "generation": {
            "provider": provider,
            "model": model,
            "generated_at": generated_at or date.today().isoformat(),
            "origin": "AI-generated illustration",
            "prompt": prompt,
            "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        },
        "professional_sources": source_references,
        "reference_sheet": master.model_dump(),
        "views": processed,
        "duplicate_pixels": False,
        "review_status": "pending_ai_visual_inspection",
        "professional_review_status": "unreviewed",
        "usage_rights_status": "internal_policy_review_pending",
        "publication_eligible": False,
        "knowledge_status": "draft",
        }
        (output_dir / "metadata.json").write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return metadata
    except BaseException:
        shutil.rmtree(output_dir, ignore_errors=True)
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--canonical-id", required=True)
    parser.add_argument("--canonical-doc-id", required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--prompt-file", type=Path, required=True)
    parser.add_argument("--sources-json", type=Path, required=True)
    parser.add_argument("--top-right-role", choices=("back", "neckline"), default="back")
    args = parser.parse_args()
    data = json.loads(args.sources_json.read_text(encoding="utf-8"))
    result = process_sheet(
        args.source, args.output_dir,
        canonical_id=args.canonical_id,
        canonical_doc_id=args.canonical_doc_id,
        title=args.title,
        prompt=args.prompt_file.read_text(encoding="utf-8"),
        source_references=data,
        top_right_role=args.top_right_role,
    )
    print(json.dumps({"canonical_id": result["canonical_id"], "views": len(result["views"]), "output_dir": str(args.output_dir)}))


if __name__ == "__main__":
    main()
