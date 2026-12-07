from datetime import date
from hashlib import sha256

from PIL import Image
from pydantic import HttpUrl, ValidationError
import pytest

from app.data.ffo import corpus, visual_assets
from app.data.ffo.visual_assets import VisualError, import_local_image, optimize_webp
from app.data.ffo.visual_references import (
    KnowledgePin, LocalVisualReferences, PhotoSource, Provenance, SourceCandidate,
    VisualAsset, VisualClaimPin, VisualManifest, VisualQuality, VisualReferenceSet,
)


@pytest.fixture(scope="module")
def index():
    return corpus.build_index(corpus.load_documents())


@pytest.fixture
def record(tmp_path):
    assets = []
    for view, color in zip(("front", "left", "right", "back"), ("red", "green", "blue", "brown"), strict=True):
        source = tmp_path / f"{view}.png"
        Image.new("RGB", (40, 50), color).save(source)
        file = import_local_image(source, tmp_path, "fixture", source.name)
        assets.append(VisualAsset(asset_id=f"fixture-{view}", viewpoint=view, file=file, annotation_review="pending"))
    return VisualReferenceSet(
        set_id="fixture", canonical_id="hair-textured-quiff", category="hairstyle",
        variation="Synthetic test rectangles", status="draft", matched=True,
        concept_pin=KnowledgePin(doc_id="term-hair-textured-quiff", revision=1),
        provenance=Provenance(
            source_type="synthetic_illustration", source_or_tool="Pillow", creator=None,
            date=date(2026, 12, 4), inputs=("Test colors",), masters=(assets[0].file,),
            permission="internal_only", internal_use="granted", publication="pending", training="unknown",
        ),
        quality=VisualQuality(
            resolution="below_target", consistency="unreviewed", construction_review="pending",
            professional_review="unreviewed",
        ),
        assets=tuple(assets),
    )


def registry(tmp_path, index, *records):
    return LocalVisualReferences(VisualManifest(version=1, sets=records), index, tmp_path)


def change_asset(record, position, **updates):
    assets = list(record.assets)
    assets[position] = assets[position].model_copy(update=updates)
    return record.model_copy(update={"assets": tuple(assets)})


@pytest.fixture
def independent(record, tmp_path):
    assets = []
    for number, asset in enumerate(record.assets):
        source = PhotoSource(
            source_url=HttpUrl(f"https://example.org/{number}"), platform="Synthetic fixture",
            creator=None, accessed=date(2026, 12, 4), license="Test-only license",
            license_evidence=HttpUrl(f"https://example.org/{number}/rights"),
            attribution="Test credit", subject_rights="Fixture with no actual subject",
            internal_use="granted", commercial_display="unknown", optimization="granted",
            training="unknown",
        )
        file = optimize_webp(tmp_path, asset.file.key, f"independent-{number}.webp")
        assets.append(asset.model_copy(update={
            "asset_id": f"independent-{number}", "viewpoint": "front",
            "original": asset.file, "file": file, "photo_source": source,
        }))
    return record.model_copy(update={
        "set_id": "independent", "matched": False, "assets": tuple(assets[:2]),
        "quality": record.quality.model_copy(update={"consistency": "not_applicable"}),
        "provenance": record.provenance.model_copy(update={"source_type": "real_photograph", "masters": ()}),
    })


def test_mixed_retrieval_with_repeated_independent_viewpoints(tmp_path, index, record, independent):
    references = registry(tmp_path, index, record, independent)
    assert references.list_internal(record.canonical_id) == (record, independent)
    assert references.get_internal_view(independent.set_id, "front") is None
    assert references.list_internal_views(independent.set_id, "front") == independent.assets
    assert references.list_internal_views(independent.set_id, "back") == ()
    assert independent.assets[0].photo_source.source_url != independent.assets[1].photo_source.source_url
    assert not references.customer_eligible(independent.set_id)
    assert not references.training_eligible(independent.set_id)


def test_real_requires_individual_provenance(tmp_path, index, independent):
    with pytest.raises(VisualError, match="individual source provenance"):
        registry(tmp_path, index, change_asset(independent, 0, photo_source=None))


@pytest.mark.parametrize("permission", ["internal_use", "optimization"])
def test_photo_with_unknown_permission_is_excluded(tmp_path, index, independent, permission):
    source = independent.assets[0].photo_source.model_copy(update={permission: "unknown"})
    references = registry(tmp_path, index, change_asset(independent, 0, photo_source=source))
    assert references.list_internal(independent.canonical_id) == ()


def test_independent_cannot_claim_matched_capture(tmp_path, index, independent):
    invalid = independent.model_copy(update={"capture_evidence": "Unrelated photo pages"})
    with pytest.raises(VisualError, match="without a matched capture claim"):
        registry(tmp_path, index, invalid)


def test_real_matched_requires_capture_evidence_and_complete_views(tmp_path, index, independent):
    matched = independent.model_copy(update={
        "matched": True, "quality": independent.quality.model_copy(update={"consistency": "uncertain"}),
        "assets": independent.assets[:1],
    })
    with pytest.raises(VisualError, match="capture evidence"):
        registry(tmp_path, index, matched)
    with pytest.raises(VisualError, match="Missing required viewpoints"):
        registry(tmp_path, index, matched.model_copy(update={"capture_evidence": "Test capture log"}))


def test_independent_duplicate_original_cannot_pass_as_other_photo(tmp_path, index, independent):
    with pytest.raises(VisualError, match="Duplicate image content"):
        registry(tmp_path, index, change_asset(independent, 1, original=independent.assets[0].original))


def test_source_candidates_are_separate_from_local_assets(tmp_path, index, record):
    candidate = SourceCandidate(
        canonical_id=record.canonical_id, source_url=HttpUrl("https://example.org/candidate"),
        creator=None, platform="Example", accessed=date(2026, 12, 4),
        disposition="permission_needed", notes="Illustration with unverified rights",
    )
    manifest = VisualManifest(version=1, sets=(record,), source_candidates=(candidate,))
    references = LocalVisualReferences(manifest, index, tmp_path)
    assert references.list_source_candidates(record.canonical_id) == (candidate,)
    assert references.list_internal(record.canonical_id) == (record,)
    with pytest.raises(VisualError, match="Unknown candidate canonical"):
        LocalVisualReferences(manifest.model_copy(update={
            "source_candidates": (candidate.model_copy(update={"canonical_id": "invalid"}),),
        }), index, tmp_path)


def test_import_preserves_bytes_and_computes_dimensions(tmp_path, record):
    image = record.assets[0].file
    expected = (tmp_path / "front.png").read_bytes()
    assert (tmp_path / image.key).read_bytes() == expected
    assert (image.width, image.height, image.bytes, image.sha256) == (
        40, 50, len(expected), sha256(expected).hexdigest(),
    )
    with pytest.raises(VisualError, match="already exists"):
        import_local_image(tmp_path / "front.png", tmp_path, "fixture", "front.png")


@pytest.mark.parametrize(
    "filename, content, error",
    [("corrupt.png", b"not an image", "decode"), ("wrong.gif", None, "Unsupported"),
     ("truncated.png", b"\x89PNG\r\n\x1a\n", "decode")],
)
def test_invalid_import(tmp_path, filename, content, error):
    source = tmp_path / filename
    if content is None:
        Image.new("RGB", (4, 5), "red").save(source)
    else:
        source.write_bytes(content)
    with pytest.raises(VisualError, match=error):
        import_local_image(source, tmp_path, "fixture", filename)
    assert not (tmp_path / "fixture").exists()


@pytest.mark.parametrize("unsafe", ["..", "../escape", "C:drive", "one\\two", "CON"])
def test_unsafe_set_key(tmp_path, unsafe):
    with pytest.raises(VisualError):
        import_local_image(tmp_path / "unused.png", tmp_path, unsafe, "source.png")


def test_import_checks_pixel_limit(tmp_path, monkeypatch):
    source = tmp_path / "large.png"
    Image.new("RGB", (8, 8)).save(source)
    monkeypatch.setattr(visual_assets, "MAX_OUTPUT_IMAGE_PIXELS", 63)
    with pytest.raises(VisualError, match="pixel limit"):
        import_local_image(source, tmp_path, "fixture", source.name)


def test_thumbnail_and_no_forced_upscale(tmp_path, record):
    original = record.assets[0].file
    thumbnail = optimize_webp(tmp_path, original.key, "thumb.webp", max_dimensions=(20, 25))
    assert (thumbnail.format, thumbnail.width, thumbnail.height) == ("WEBP", 20, 25)
    converted = optimize_webp(tmp_path, original.key, "full.webp")
    assert (converted.width, converted.height) == (40, 50)
    preserved = optimize_webp(tmp_path, "full.webp", "preserved.webp")
    assert preserved.sha256 == converted.sha256


@pytest.mark.parametrize(
    "field, value, error",
    [("asset_id", "fixture-left", "Duplicate asset"), ("viewpoint", "left", "Duplicate viewpoint")],
)
def test_duplicate_asset_and_view(tmp_path, index, record, field, value, error):
    with pytest.raises(VisualError, match=error):
        registry(tmp_path, index, change_asset(record, 0, **{field: value}))


def test_duplicate_set(tmp_path, index, record):
    with pytest.raises(VisualError, match="Duplicate reference-set"):
        registry(tmp_path, index, record, record)


def test_missing_view_is_category_specific(tmp_path, index, record):
    partial = record.model_copy(update={"assets": record.assets[:1]})
    with pytest.raises(VisualError, match="Missing required viewpoints"):
        registry(tmp_path, index, partial)
    assert registry(tmp_path, index, partial.model_copy(update={"category": "discovery"}))


def test_duplicate_image_under_different_filename(tmp_path, index, record):
    copied = import_local_image(tmp_path / "left.png", tmp_path, record.set_id, "copy.png")
    with pytest.raises(VisualError, match="Duplicate image"):
        registry(tmp_path, index, change_asset(record, 0, file=copied))


def test_unknown_concept(tmp_path, index, record):
    with pytest.raises(VisualError, match="Unknown canonical"):
        registry(tmp_path, index, record.model_copy(update={"canonical_id": "hair-unknown"}))


@pytest.mark.parametrize(
    "doc_id, revision, claim_id, error",
    [("nonexistent", 1, "unknown", "Unknown document"),
     ("rule-hairstyle-lifted-quiff-construction", 2, "lifted-quiff-construction", "Stale revision"),
     ("rule-hairstyle-lifted-quiff-construction", 1, "unknown", "Unknown claim")],
)
def test_bad_claim_pins(tmp_path, index, record, doc_id, revision, claim_id, error):
    pin = VisualClaimPin(doc_id=doc_id, revision=revision, claim_id=claim_id, relevance="context_only")
    with pytest.raises(VisualError, match=error):
        registry(tmp_path, index, change_asset(record, 0, claim_pins=(pin,)))


@pytest.mark.parametrize("delete", [False, True])
def test_integrity_failure(tmp_path, index, record, delete):
    target = tmp_path / record.assets[1].file.key
    if delete:
        target.unlink()
    else:
        Image.new("RGB", (40, 50), "black").save(target)
    with pytest.raises(VisualError, match="File integrity mismatch|Cannot read"):
        registry(tmp_path, index, record)


def test_draft_internal_retrieval_and_missing_visual_set(tmp_path, index, record):
    data = VisualManifest(version=1, sets=(record,))
    path = tmp_path / "manifest.json"
    path.write_text(data.model_dump_json(), encoding="utf-8")
    references = LocalVisualReferences.load(path, index, tmp_path)
    assert references.get_internal(record.set_id) == record
    assert references.get_internal_view(record.set_id, "left") == record.assets[1]
    assert references.list_internal(record.canonical_id) == (record,)
    assert references.list_internal("hair-ponytail") == ()
    assert references.get_internal_view("missing", "left") is None
    assert not references.customer_eligible(record.set_id)
    assert not references.training_eligible(record.set_id)


@pytest.mark.parametrize("permission", ["unknown", "granted"])
def test_manifest_cannot_authorize_publication(tmp_path, index, record, permission):
    provenance = record.provenance.model_copy(update={"publication": permission, "training": "granted"})
    published = record.model_copy(update={"status": "published", "provenance": provenance})
    references = registry(tmp_path, index, published)
    assert not references.customer_eligible(record.set_id)
    assert not references.training_eligible(record.set_id)


def test_withdrawn_asset_withholds_set_even_after_file_removal(tmp_path, index, record):
    (tmp_path / record.assets[1].file.key).unlink()
    references = registry(tmp_path, index, change_asset(record, 1, status="withdrawn"))
    assert references.get_internal(record.set_id) is None
    assert references.list_internal(record.canonical_id) == ()
    assert not references.customer_eligible(record.set_id)


def test_invalid_manifest_states_are_rejected(record):
    raw = VisualManifest(version=1, sets=(record,)).model_dump_json()
    for before, after in [
        ('"category":"hairstyle"', '"category":"unknown"'),
        ('"viewpoint":"left"', '"viewpoint":"side"'),
        ('"status":"draft"', '"status":"approved"'),
        ('"permission":"internal_only"', '"permission":"cleared"'),
        ('"width":40', '"width":0'),
        ('"key":"fixture/originals/front.png"', '"key":"../front.png"'),
    ]:
        assert before in raw
        with pytest.raises(ValidationError):
            VisualManifest.model_validate_json(raw.replace(before, after, 1))
