"""K15.1 cross-consumer contract, FFO bridge parity, and fail-closed baseline tests."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient

from app.api.deps import get_current_user_id
from app.data.ffo import corpus
from app.domain.ports.repositories import CatalogProductRecord
from app.domain.services import trends as trend_domain
from app.domain.services.ffo_bridge import map_product_attributes_to_ffo
from app.infrastructure.db.session import get_db
from app.main import app


class _ForbiddenDB:
    """Fail immediately if a dormant route touches DB before its fail-closed gate."""

    def __getattr__(self, name: str):
        raise AssertionError(f"Dormant guidance route touched DB before gate: {name}")


def _product(
    *,
    title: str = "Generic Item",
    subcategory: str | None = None,
    category: str = "apparel",
    **attributes,
) -> CatalogProductRecord:
    return CatalogProductRecord(
        id=uuid4(),
        title=title,
        category=category,
        subcategory=subcategory,
        attributes={k: v for k, v in attributes.items() if v is not None},
    )


def test_k15_1_corpus_baseline_reconciliation():
    docs = corpus.load_documents()
    index = corpus.build_index(docs)
    schemas = list((Path(corpus.__file__).resolve().parent / "schemas").glob("*.schema.json"))

    assert len(schemas) == 28
    assert len(docs) == 489
    assert dict(Counter(d["status"] for d in docs)) == {
        "published": 66,
        "reviewed": 9,
        "draft": 414,
    }
    assert dict(Counter(d["doc_type"] for d in docs)) == {
        "term": 222,
        "rule": 194,
        "relationship": 62,
        "alias": 11,
    }

    claims_docs = [d for d in docs if d.get("claims")]
    assert len(claims_docs) == 196
    assert sum(len(d["claims"]) for d in claims_docs) == 431

    null_conf = [d for d in docs if (d.get("provenance") or {}).get("confidence") is None]
    assert len(null_conf) == 413
    assert all(d["status"] == "draft" for d in null_conf)

    assert all(corpus.validate_document(d) == [] for d in docs)
    assert all(corpus.stale_claim_review_ids(d) == () for d in docs)
    assert len(index["by_id"]) == 489

    published_docs = [d for d in docs if d["status"] == "published"]
    assert (
        corpus.content_digest(published_docs)
        == "88bbc3eaf39acd884c823d75912418d4fed3846ae1b9eb6054661c2bee3e8083"
    )
    assert (
        corpus.content_digest(docs)
        == "6836d8e7ac7ea78615930631030bc3f533e770b1a2afcc81993f45ec21fc9b98"
    )


def test_k15_1_ffo_bridge_exact_vs_legacy_parity():
    # 1. Exact concepts: exact_canonical_ids == canonical_ids
    exact = map_product_attributes_to_ffo(
        _product(
            title="Cotton Shirt",
            color="navy",
            material="cotton",
            fit="relaxed",
            silhouette="a-line",
            style_tags=["minimalist"],
        )
    )
    assert exact.canonical_ids == {"a-line", "cotton", "minimalist", "navy", "relaxed-fit"}
    assert exact.exact_canonical_ids == exact.canonical_ids

    # 2. Approved aliases: equivalent alias enters exact; narrower/broader alias stays legacy-only
    aliases = map_product_attributes_to_ffo(
        _product(
            title="Tote Bag",
            subcategory="tote bag",
            color="burgundy",
            style_tags=["quiet luxury"],
        )
    )
    assert aliases.canonical_ids == {"burgundy", "canvas-tote", "quiet-luxury"}
    assert aliases.exact_canonical_ids == {"burgundy", "quiet-luxury"}

    # 3. Approximate legacy matches & draft/reviewed exclusion
    approx = map_product_attributes_to_ffo(
        _product(
            title="Loose Jeans",
            subcategory="tote",
            color="blue",
            material="denim blend",
            fit="loose",
            style_tags=["old money", "grunge", "punk"],
        )
    )
    assert {"canvas-tote", "denim", "punk", "quiet-luxury", "relaxed-fit", "wide_leg_jeans"} <= approx.canonical_ids
    # Approximate hints & draft 'grunge' stay out of exact_canonical_ids
    assert approx.exact_canonical_ids == set()

    # 4. Unresolved, unknown, and missing attributes remain empty without fabrication
    unresolved = map_product_attributes_to_ffo(
        _product(
            title="Quantum Jacket",
            subcategory="spacesuit",
            color="ultraviolet",
            material="unobtanium",
            pattern="fractal",
            fit="hyperfit",
            silhouette="tesseract",
            style_tags=["cyberbaroque"],
        )
    )
    assert unresolved.canonical_ids == set()
    assert unresolved.exact_canonical_ids == set()
    assert set(unresolved.unmapped_attributes.keys()) == {
        "subcategory",
        "color",
        "material",
        "pattern",
        "fit",
        "silhouette",
        "style_tags",
    }

    missing = map_product_attributes_to_ffo(_product(title="", subcategory=None))
    assert missing.is_empty
    assert missing.unmapped_attributes == {}


def test_k15_1_all_seven_guidance_apis_fail_closed_in_production():
    owner_id = uuid4()
    client = TestClient(app, raise_server_exceptions=False)

    cases = [
        (
            "/v1/analysis/grooming/guidance/v1",
            {
                "contract_version": "k8r4.v1",
                "operation": "evaluate",
                "journey": "beard",
                "selection": {"profiles": ["grooming-anchor-beard"], "context": {}},
            },
            "status",
        ),
        (
            "/v1/analysis/color/guidance/v1",
            {
                "contract_version": "k9.3.v1",
                "operation": "evaluate",
                "items": [{"item_id": "i1", "color": "navy"}],
            },
            "status",
        ),
        (
            "/v1/analysis/garment/guidance/v1",
            {
                "contract_version": "k10.3.v1",
                "operation": "evaluate",
                "items": [{"item_id": "i1", "category": "shirt"}],
            },
            "status",
        ),
        (
            "/v1/analysis/outfit/guidance/v1",
            {
                "contract_version": "k11.3.v1",
                "operation": "evaluate",
                "current_items": [{"item_id": "i1", "category": "top"}],
            },
            "overall_status",
        ),
        (
            "/v1/analysis/aesthetic/guidance/v1",
            {
                "operation": "evaluate",
                "target_aesthetics": ["minimalist"],
            },
            "overall_status",
        ),
        (
            "/v1/analysis/occasion/guidance/v1",
            {
                "operation": "evaluate",
                "occasion": "office",
            },
            "overall_status",
        ),
        (
            "/v1/trends/evaluation/v1",
            {
                "conceptQuery": "wide leg jeans",
            },
            "status",
        ),
    ]

    for path, body, status_key in cases:
        unauth = client.post(path, json=body)
        assert unauth.status_code == 401, f"{path} unauth returned {unauth.status_code}"

        guest = client.post(f"{path}/ephemeral", json=body)
        assert guest.status_code == 503, f"{path}/ephemeral returned {guest.status_code}"
        assert guest.json()[status_key] == "knowledge_unavailable"

        app.dependency_overrides[get_current_user_id] = lambda: owner_id
        app.dependency_overrides[get_db] = lambda: _ForbiddenDB()
        try:
            auth = client.post(path, json=body)
        finally:
            app.dependency_overrides.clear()

        assert auth.status_code == 503, f"{path} auth returned {auth.status_code}"
        payload = auth.json()
        assert payload[status_key] == "knowledge_unavailable"
        if "customer_eligible" in payload:
            assert payload["customer_eligible"] is False
        if "eligibility" in payload and isinstance(payload["eligibility"], dict):
            eligible = payload["eligibility"].get("customer_eligible")
            if eligible is None:
                eligible = payload["eligibility"].get("customerEligible")
            assert eligible is False

    assert trend_domain.DEMAND_SIGNAL_AVAILABLE is False
