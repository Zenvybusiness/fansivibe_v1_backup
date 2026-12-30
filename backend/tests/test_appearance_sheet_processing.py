from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from app.data.ffo.appearance_sheet_processing import process_sheet


def _sheet(path: Path) -> None:
    image = Image.new("RGB", (1024, 1024), "#f1e8da")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 507, 507), fill="#803020")
    draw.rectangle((516, 0, 1023, 507), fill="#204080")
    draw.rectangle((0, 516, 507, 1023), fill="#207040")
    draw.rectangle((516, 516, 1023, 1023), fill="#804020")
    image.save(path)


def _process(source: Path, output: Path):
    return process_sheet(
        source, output,
        canonical_id="hair-french-crop",
        canonical_doc_id="term-hair-french-crop",
        title="French crop",
        prompt="Test prompt",
        source_references=[],
    )


def test_splits_equal_webp_views_and_metadata(tmp_path):
    source = tmp_path / "sheet.png"
    _sheet(source)
    output = tmp_path / "draft" / "hair-french-crop"

    metadata = _process(source, output)

    assert [view["view_role"] for view in metadata["views"]] == ["front", "back", "left", "right"]
    assert len({view["pixel_sha256"] for view in metadata["views"]}) == 4
    assert all((output / view["file"]["key"]).is_file() for view in metadata["views"])
    assert all(view["file"]["format"] == "WEBP" for view in metadata["views"])
    assert metadata["publication_eligible"] is False


def test_neckline_view_uses_detail_filename(tmp_path):
    source = tmp_path / "sheet.png"
    _sheet(source)
    output = tmp_path / "draft" / "grooming-short-boxed-beard"

    metadata = process_sheet(
        source, output,
        canonical_id="grooming-short-boxed-beard",
        canonical_doc_id="term-grooming-short-boxed-beard",
        title="Short boxed beard",
        prompt="Test prompt",
        source_references=[],
        top_right_role="neckline",
    )

    assert [view["view_role"] for view in metadata["views"]] == ["front", "neckline", "left", "right"]
    assert (output / "neckline.webp").is_file()


@pytest.mark.parametrize("kind", ["corrupt", "nonsquare"])
def test_rejects_invalid_sheet(tmp_path, kind):
    source = tmp_path / "bad.png"
    if kind == "corrupt":
        source.write_bytes(b"not an image")
    else:
        Image.new("RGB", (1024, 768), "white").save(source)

    with pytest.raises(ValueError):
        _process(source, tmp_path / "draft" / "bad")


def test_rejects_duplicate_angles_without_leaving_partial_assets(tmp_path):
    source = tmp_path / "duplicates.png"
    Image.new("RGB", (1024, 1024), "#f1e8da").save(source)
    output = tmp_path / "draft" / "duplicate"

    with pytest.raises(ValueError, match="Duplicate angle pixels"):
        _process(source, output)

    assert not output.exists()
