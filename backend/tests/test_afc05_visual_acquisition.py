"""AFC-05 — Visual Acquisition, Rights Gate, Processing, Variant Ownership & AFC-02->05 Pipeline Tests."""

from __future__ import annotations

import io
from pathlib import Path

from PIL import Image

from app.domain.services.collection_planner import CollectionObjective, generate_collection_plan
from app.domain.services.product_acquisition import acquire_from_task
from app.domain.services.product_discovery import LocalCatalogueDiscoveryAdapter, run_discovery_task
from app.domain.services.visual_acquisition import (
    acquire_visual_package,
    classify_image_role,
    validate_and_process_image,
    validate_visual_rights,
)


def _make_png(color=(255, 255, 255), size=(320, 400)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color=color).save(buf, format="PNG")
    return buf.getvalue()


def test_01_rights_gate_blocks_unapproved_and_screenshots():
    assert validate_visual_rights({"rights_status": "rights_check_required", "allow_r2_upload": False})[0] is False
    assert validate_visual_rights({"rights_status": "internal_evidence_only", "allow_r2_upload": True, "rights_evidence_ref": "shot"})[0] is False
    # Bare Boolean/status without rights evidence MUST fail closed
    assert validate_visual_rights({"rights_status": "approved_for_public", "allow_r2_upload": True}) == (False, "missing_rights_evidence")
    # Local processing allowed with evidence even when R2 upload is False
    assert validate_visual_rights(
        {"rights_status": "approved_for_public", "allow_r2_upload": False, "rights_evidence_ref": "LIC-2026-01"},
        require_r2_upload=False,
    ) == (True, "approved_for_public")
    # Live R2 gate still fails closed when allow_r2_upload is False
    assert validate_visual_rights(
        {"rights_status": "approved_for_public", "allow_r2_upload": False, "rights_evidence_ref": "LIC-2026-01"},
        require_r2_upload=True,
    ) == (False, "allow_r2_upload_false")
    assert validate_visual_rights({"rights_status": "withdrawn", "allow_r2_upload": True, "rights_evidence_ref": "LIC-1"})[0] is False
    assert validate_visual_rights(
        {"rights_status": "approved_for_public", "allow_r2_upload": True, "rights_evidence_ref": "LIC-2026-01"},
        require_r2_upload=True,
    ) == (True, "approved_for_public")


def test_02_image_validation_and_thumbnail_generation():
    raw = _make_png((20, 40, 80), (600, 800))
    proc = validate_and_process_image(raw)
    assert proc["ok"] is True
    assert proc["mime_type"] == "image/png"
    assert proc["width"] == 600 and proc["height"] == 800
    assert proc["resolution_tier"] == "low_resolution" and proc["hold_for_review"] is True
    assert proc["upscaled"] is False
    acc = validate_and_process_image(_make_png((20, 40, 80), (640, 800)))
    assert acc["resolution_tier"] == "acceptable" and acc["hold_for_review"] is False
    hi = validate_and_process_image(_make_png((20, 40, 80), (1024, 1280)))
    assert hi["resolution_tier"] == "high_res" and hi["hold_for_review"] is False
    assert len(proc["sha256"]) == 64 and len(proc["ahash"]) == 16
    assert proc["thumbnail_bytes"].startswith(b"RIFF")  # WebP header

    assert validate_and_process_image(b"not-an-image")["ok"] is False
    assert validate_and_process_image(b"\x89PNG\r\n\x1a\ncorrupt")["ok"] is False
    assert validate_and_process_image(raw, max_bytes=50)["ok"] is False
    assert validate_and_process_image(raw, max_pixels=100)["ok"] is False


def test_03_role_classification_and_primary_selection_never_picks_size_chart(tmp_path: Path):
    assert classify_image_role({}, source_url="https://cdn.example.com/shirt_size_chart.png") == "size_chart"
    assert classify_image_role({"intended_role": "front"}) == "front"

    chart_bytes = _make_png((250, 250, 250), (800, 800))
    front_bytes = _make_png((10, 20, 30), (500, 600))
    dup_bytes = front_bytes

    handoffs = [
        {"source_url": "https://cdn.example.com/size_chart.png", "source_id": "synth", "intended_role": "size_chart", "rights_status": "approved_for_public", "rights_evidence_ref": "SYNTH-LIC-1", "allow_r2_upload": False},
        {"source_url": "https://cdn.example.com/front.png", "source_id": "synth", "intended_role": "front", "rights_status": "approved_for_public", "rights_evidence_ref": "SYNTH-LIC-1", "allow_r2_upload": False},
        {"source_url": "https://cdn.example.com/front-dup.png", "source_id": "synth", "intended_role": "detail", "rights_status": "approved_for_public", "rights_evidence_ref": "SYNTH-LIC-1", "allow_r2_upload": False},
    ]
    data_map = {
        "https://cdn.example.com/size_chart.png": chart_bytes,
        "https://cdn.example.com/front.png": front_bytes,
        "https://cdn.example.com/front-dup.png": dup_bytes,
    }
    pkg = acquire_visual_package(
        candidate_id="CAND-1",
        product_title="Synth Shirt",
        handoffs=handoffs,
        byte_provider=lambda u: data_map[u],
        storage_dir=tmp_path,
        dns_resolver=lambda _h: ["93.184.216.34"],
    )
    assert pkg["status"] == "PARTIAL_VISUALS"  # 1 exact duplicate rejected
    assert pkg["counts"]["duplicates"] == 1
    assert pkg["counts"]["processed"] == 2
    assert pkg["live_r2_written"] is False
    assert pkg["auto_publish_allowed"] is False
    primary = [a for a in pkg["assets"] if a["is_primary"]][0]
    assert primary["role"] == "front"  # NOT size_chart!
    assert (tmp_path / primary["original_object_key"]).exists()
    assert (tmp_path / primary["thumbnail_object_key"]).exists()


def test_04_cross_product_variant_rejection_and_vision_fallback(tmp_path: Path):
    img_bytes = _make_png((100, 120, 140))
    res = acquire_visual_package(
        candidate_id="CAND-V",
        product_title="Variant Shirt",
        handoffs=[
            {"source_url": "https://cdn.example.com/foreign.png", "source_id": "synth", "variant_id": "FOREIGN-VAR", "rights_status": "approved_for_public", "rights_evidence_ref": "SYNTH-LIC-V", "allow_r2_upload": True},
            {"source_url": "https://cdn.example.com/valid.png", "source_id": "synth", "variant_id": "OWN-VAR", "rights_status": "approved_for_public", "rights_evidence_ref": "SYNTH-LIC-V", "allow_r2_upload": True},
        ],
        valid_variant_ids=("OWN-VAR",),
        byte_provider=lambda _u: img_bytes,
        storage_dir=tmp_path,
        dns_resolver=lambda _h: ["93.184.216.34"],
        vision_classifier=lambda _b: {"ok": False, "error": "ollama_down"},
    )
    assert res["status"] == "VARIANT_REVIEW_REQUIRED"
    assert res["counts"]["variant_issues"] == 1
    assert any("vision_classifier_unavailable" in w for w in res["warnings"])


def test_05_end_to_end_afc02_to_afc05_synthetic_pipeline(tmp_path: Path):
    """Connected executable pipeline: 'Collect five men's shirts' (SYNTHETIC FIXTURES ONLY)."""
    plan = generate_collection_plan(CollectionObjective(
        name="Synthetic 5-Shirt Visual Pipeline",
        target_count=5,
        categories=(("Clothing", "Shirts"),),
    ))
    synth_catalog = [
        {
            "listing_id": f"SYN-SH-{i}",
            "title": f"Synthetic Shirt {i} Smart Casual Regular White",
            "brand": "SynthWear",
            "article_id": f"SW-{i:03d}",
            "subcategory": "Shirts",
            "color": "White",
            "material": "Cotton",
            "fit": "Regular",
            "price_inr": 700 + i * 50,
            "product_url": f"https://synth.example.com/p/sh-{i}",
            "image_urls": [f"https://synth.example.com/img/sh-{i}-front.png"],
        }
        for i in range(1, 6)
    ]
    disc = run_discovery_task(
        plan["discovery_tasks"][0],
        adapters=[LocalCatalogueDiscoveryAdapter(source_id="research_package", allowed_domains=("synth.example.com",), records=synth_catalog)],
    )
    by_url = {r["product_url"]: r for r in synth_catalog}
    assert len(disc["acquisition_tasks"]) == 5

    # Default AFC-04 handoff MUST stay RIGHTS_BLOCKED (no auto-rehosting!)
    first_acq = acquire_from_task(
        disc["acquisition_tasks"][0],
        source_kind="structured_feed",
        source_payload=by_url[disc["acquisition_tasks"][0]["source_url"]],
        dns_resolver=lambda _h: ["93.184.216.34"],
    )
    blocked_vis = acquire_visual_package(
        candidate_id=disc["acquisition_tasks"][0]["candidate_id"],
        product_title="Synthetic Shirt 1",
        handoffs=first_acq["visual_handoff"],
        storage_dir=tmp_path,
    )
    assert blocked_vis["status"] == "RIGHTS_BLOCKED"
    assert blocked_vis["afc06_handoff_ready"] is False

    # Authorized synthetic test assets flow end-to-end into isolated local storage
    ready = 0
    for idx, acq_task in enumerate(disc["acquisition_tasks"], start=1):
        acq = acquire_from_task(
            acq_task,
            source_kind="structured_feed",
            source_payload=by_url[acq_task["source_url"]],
            dns_resolver=lambda _h: ["93.184.216.34"],
        )
        auth_handoffs = [{**h, "rights_status": "approved_for_public", "rights_evidence_ref": "SYNTH-LIC-PIPE", "allow_r2_upload": False} for h in acq["visual_handoff"]]
        img = _make_png((idx * 40, idx * 30, 200))
        vis = acquire_visual_package(
            candidate_id=acq_task["candidate_id"],
            product_title=f"Synthetic Shirt {idx}",
            handoffs=auth_handoffs,
            byte_provider=lambda _u, b=img: b,
            storage_dir=tmp_path,
            dns_resolver=lambda _h: ["93.184.216.34"],
        )
        assert vis["status"] == "VISUAL_READY"
        assert vis["afc06_handoff_ready"] is True
        assert vis["live_r2_written"] is False
        assert vis["auto_publish_allowed"] is False
        assert all(a["r2_upload_eligible"] is False for a in vis["assets"])
        ready += 1
    assert ready == 5
