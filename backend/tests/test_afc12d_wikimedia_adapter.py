"""AFC-12D — Wikimedia Commons Independent Reference Adapter Tests."""

from __future__ import annotations

from app.domain.services.wikimedia_reference_adapter import (
    discover_wikimedia_references,
    is_license_permitted,
)


def test_01_license_allowlist_fails_closed():
    assert is_license_permitted("CC0") is True
    assert is_license_permitted("CC BY 4.0") is True
    assert is_license_permitted("CC BY-SA 4.0") is True
    assert is_license_permitted("Public domain") is True
    assert is_license_permitted("CC BY-NC 4.0") is False
    assert is_license_permitted("CC BY-ND 4.0") is False
    assert is_license_permitted("Fair use") is False
    assert is_license_permitted(None) is False
    assert is_license_permitted("") is False


def test_02_discovery_filters_licenses_and_preserves_attribution():
    class _FakeResp:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "query": {
                    "pages": {
                        "101": {
                            "pageid": 101,
                            "index": 1,
                            "title": "File:Oxford_Shirt_Reference.jpg",
                            "imageinfo": [{
                                "url": "https://upload.wikimedia.org/ox.jpg",
                                "descriptionurl": "https://commons.wikimedia.org/wiki/File:Oxford_Shirt_Reference.jpg",
                                "mime": "image/jpeg",
                                "width": 1000,
                                "height": 1200,
                                "extmetadata": {
                                    "LicenseShortName": {"value": "CC BY-SA 4.0"},
                                    "Artist": {"value": "<span>Test Photographer</span>"},
                                    "ImageDescription": {"value": "Classic cotton oxford shirt."},
                                },
                            }],
                        },
                        "102": {
                            "pageid": 102,
                            "index": 2,
                            "title": "File:Restricted_Photo.jpg",
                            "imageinfo": [{
                                "url": "https://upload.wikimedia.org/nc.jpg",
                                "mime": "image/jpeg",
                                "extmetadata": {"LicenseShortName": {"value": "CC BY-NC 4.0"}},
                            }],
                        },
                    }
                }
            }

    res = discover_wikimedia_references(
        "oxford shirt",
        primary_category="Clothing",
        primary_subcategory="Shirts",
        limit=2,
        http_get=lambda *a, **kw: _FakeResp(),
    )
    assert len(res["accepted"]) == 1
    assert len(res["rejected"]) == 1
    item = res["accepted"][0]
    assert item["source_product_id"] == "wikimedia:101"
    assert item["license"] == "CC BY-SA 4.0"
    assert "Test Photographer" in item["attribution_text"]
    assert item["retailer_offers"] == []
    assert "license_blocked" in res["rejected"][0]["reason"]


def test_03_categorymembers_discovery_with_canonical_beard_category():
    from app.domain.catalogue_contract import valid_category_pairs
    from app.domain.services.wikimedia_reference_adapter import discover_wikimedia_category_references

    assert ("Beard and grooming", "Beard styles") in valid_category_pairs()

    class _FakeCatResp:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "query": {
                    "pages": {
                        "201": {
                            "pageid": 201,
                            "title": "File:Full_Beard_Example.jpg",
                            "imageinfo": [{
                                "url": "https://upload.wikimedia.org/beard.jpg",
                                "descriptionurl": "https://commons.wikimedia.org/wiki/File:Full_Beard_Example.jpg",
                                "mime": "image/jpeg",
                                "width": 900,
                                "height": 1100,
                                "extmetadata": {
                                    "LicenseShortName": {"value": "CC0"},
                                    "Artist": {"value": "Anon"},
                                },
                            }],
                        }
                    }
                }
            }

    res = discover_wikimedia_category_references(
        "Category:Beards",
        primary_category="Beard and grooming",
        primary_subcategory="Beard styles",
        limit=2,
        http_get=lambda *a, **kw: _FakeCatResp(),
    )
    assert len(res["accepted"]) == 1
    assert res["accepted"][0]["primary_category"] == "Beard and grooming"
    assert res["accepted"][0]["primary_subcategory"] == "Beard styles"
    assert res["accepted"][0]["retailer_offers"] == []


def test_04_image_fingerprint_validation_and_ahash_distance() -> None:
    from io import BytesIO
    import pytest
    from PIL import Image
    from app.application.orchestration_service import (
        WIKIMEDIA_DEFAULT_SLOTS,
        _ahash_distance,
        _compute_image_fingerprint,
    )

    with pytest.raises(ValueError, match="invalid_image_signature"):
        _compute_image_fingerprint(b"NOT_AN_IMAGE_AT_ALL")

    buf = BytesIO()
    Image.new("RGB", (64, 64), color=(120, 140, 160)).save(buf, format="JPEG")
    fp = _compute_image_fingerprint(buf.getvalue())
    assert fp["mime_type"] == "image/jpeg"
    assert fp["pixel_width"] == 64
    assert fp["pixel_height"] == 64
    assert len(fp["checksum_sha256"]) == 64
    assert fp["ahash"] is not None
    assert _ahash_distance(fp["ahash"], fp["ahash"]) == 0
    assert WIKIMEDIA_DEFAULT_SLOTS[("Beard and grooming", "Beard styles")][0] == "Category:Full beards"
    assert WIKIMEDIA_DEFAULT_SLOTS[("Complete outfits", "Office and interview")][0] == "Category:Men in suits"


def test_05_mandatory_visual_eligibility_gate_fails_closed() -> None:
    from types import SimpleNamespace
    from app.application.catalogue_service import _is_visual_eligibility_satisfied

    for bad_status in (
        None,
        {"status": "deferred_gpu_unavailable"},
        {"status": "deferred_gpu_busy"},
        {"status": "assessment_error"},
        {"status": "rejected_irrelevant"},
        {"status": "uncertain_needs_review"},
    ):
        ext = {"source_id": "wikimedia_commons"}
        if bad_status is not None:
            ext["_visual_assessment"] = bad_status
        e = SimpleNamespace(extension_payload=ext)
        assert _is_visual_eligibility_satisfied(e) is False

    ok_e = SimpleNamespace(
        extension_payload={
            "source_id": "wikimedia_commons",
            "_visual_assessment": {"status": "passed", "relevant": True, "category_accurate": True},
        }
    )
    assert _is_visual_eligibility_satisfied(ok_e) is True

    # Non-autonomous entry without flag is unaffected.
    other = SimpleNamespace(extension_payload={"source_id": "flipkart_authorized_fixture"})
    assert _is_visual_eligibility_satisfied(other) is True


def test_06_customer_media_eligibility_matrix():
    """All 9 customer media eligibility cases verified with real bytes and MIME checks."""
    import asyncio
    from types import SimpleNamespace
    from uuid import uuid4
    from app.application.catalogue_service import CatalogueError, get_media_content
    from app.infrastructure.db.models import CatalogueEntry, VisualAssetRow, VisualProvenance

    sample_png = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"

    class _FakeInnerStorage:
        def __init__(self):
            self.objects = {"visuals/wikimedia_commons/WM-1/original.png": sample_png}

        async def read_object(self, key, max_bytes=None):
            return self.objects[key]

    fake_storage = SimpleNamespace(_storage=_FakeInnerStorage())

    class _FakeDB:
        def __init__(self, asset, entry, prov):
            self._asset = asset
            self._entry = entry
            self._prov = prov

        def get(self, model, _id):
            if model is VisualAssetRow:
                return self._asset
            if model is CatalogueEntry:
                return self._entry
            return None

        def execute(self, _stmt):
            p = self._prov
            return SimpleNamespace(scalar_one_or_none=lambda: p)

    def _case(
        *,
        rights="approved_for_public_attribution_required",
        attribution="Author Name",
        license_label="CC BY 4.0",
        review="approved",
        pub="published",
        va_status="passed",
        attached=True,
        storage_status="available",
    ):
        eid = uuid4()
        vid = uuid4()
        asset = SimpleNamespace(
            id=uuid4(),
            visual_item_id=vid,
            catalogue_entry_id=eid if attached else None,
            object_key="visuals/wikimedia_commons/WM-1/original.png",
            thumbnail_key=None,
            content_type="image/png",
            storage_status=storage_status,
        )
        entry = SimpleNamespace(
            id=eid,
            review_status=review,
            publication_status=pub,
            extension_payload={"source_id": "wikimedia_commons", "_visual_assessment": {"status": va_status}},
        )
        prov = SimpleNamespace(
            rights_status=rights,
            attribution_text=attribution,
            license_label=license_label,
        )
        return _FakeDB(asset, entry, prov), asset.id

    def _run(db, aid):
        return asyncio.run(get_media_content(db, asset_id=aid, customer_only=True, storage=fake_storage))

    # 1. Published attribution-required asset -> accessible (bytes + MIME)
    data, ct = _run(*_case())
    assert data == sample_png and ct == "image/png"

    # 2. Published ordinary approved_for_public asset -> accessible
    data, ct = _run(*_case(rights="approved_for_public", attribution="", license_label=""))
    assert data == sample_png and ct == "image/png"

    # 3-9. All negative cases -> blocked (404)
    blocked_cases = [
        ("missing_attribution", dict(attribution="")),
        ("missing_license", dict(license_label="")),
        ("revoked_provenance", dict(rights="rights_check_required")),
        ("unpublished_entry", dict(review="pending_review", pub="not_published")),
        ("rejected_va", dict(va_status="rejected_irrelevant")),
        ("uncertain_va", dict(va_status="uncertain_needs_review")),
        ("withdrawn_entry", dict(review="rights_check_required", pub="unpublished")),
        ("unauthorized_asset_association", dict(attached=False)),
        ("removed_storage_status", dict(storage_status="removed")),
    ]
    for label, kw in blocked_cases:
        try:
            _run(*_case(**kw))
            raise AssertionError(f"Expected 404 block for {label}")
        except CatalogueError as exc:
            assert exc.status_code == 404, f"{label}: unexpected status {exc.status_code}"
