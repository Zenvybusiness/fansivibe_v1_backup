from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_current_user_id
from app.api.rate_limit import ephemeral_rate_limit
from app.api.routers import outfit_guidance as api
from app.application import outfit_guidance as guidance
from app.application import outfit_intelligence as k11
from app.data.ffo import corpus
from app.domain.ports.repositories import CatalogProductRecord, SavedLookRecord, UserProfileRecord, WardrobeItemRecord
from app.domain.services.outfit_compatibility import LookItem
from app.infrastructure.db.session import get_db
from app.main import app

INDEX = corpus.build_index(corpus.load_documents())
GATE = k11.KnowledgeEligibility.internal()
OWNER = "/v1/analysis/outfit/guidance/v1"
GUEST = OWNER + "/ephemeral"
ALICE = UUID(int=1)
BOB = UUID(int=2)
VERSION = "k11.3.v1"


def req(items=(), **overrides):
    values = dict(current_items=tuple(items), formula_id="everyday-separates", knowledge_eligibility=k11.KnowledgeEligibility.internal(), evaluation_index=INDEX)
    values.update(overrides)
    return k11.CompleteOutfitRequest(**values)


def top(item_id="top1", **overrides):
    values = dict(item_id=item_id, name="Shirt", category="tops", color="white", material="cotton", owned=True, available=True, role="top", information_state="confirmed")
    values.update(overrides)
    return k11.CompleteOutfitItem(**values)


def bottom(item_id="bottom1", **overrides):
    values = dict(item_id=item_id, name="Trousers", category="bottoms", color="black", material="cotton", owned=True, available=True, role="bottom", information_state="confirmed")
    values.update(overrides)
    return k11.CompleteOutfitItem(**values)


def api_item(item_id="top1", category="tops", **overrides):
    values = {"item_id": item_id, "name": item_id, "category": category, "color": "white", "owned": True, "source": "temporary"}
    values.update(overrides)
    return values


def evaluate(**kwargs):
    return {"contract_version": VERSION, "operation": "evaluate", **kwargs}


def wardrobe_item(item_id=None, category="tops", user_id=ALICE, **kwargs):
    now = datetime.now(timezone.utc)
    return WardrobeItemRecord(
        id=item_id or uuid4(),
        user_id=user_id,
        name=kwargs.pop("name", f"{category} item"),
        category=category,
        color=kwargs.pop("color", "navy"),
        material=kwargs.pop("material", "cotton"),
        is_favorite=False,
        image_ref=None,
        created_at=now,
        updated_at=now,
        fit=kwargs.pop("fit", None),
        fit_confidence=kwargs.pop("fit_confidence", None),
    )


def profile(user_id=ALICE, preferences=None, style_profile=None) -> UserProfileRecord:
    return UserProfileRecord(user_id=user_id, display_name="Owner", style_profile=style_profile or {}, preferences=preferences or {}, settings={}, flags={}, version=1)


@pytest.fixture
def isolated(monkeypatch):
    state = {"profile": profile(), "wardrobe": [], "saved": {}, "saved_owner": ALICE, "catalog": {}, "writes": [], "owner_reads": [], "gate": GATE}

    class Owners:
        def get_profile(self, *, user_id):
            state["owner_reads"].append(user_id)
            if user_id != ALICE:
                return None
            return state["profile"]

        def __getattr__(self, name):
            if name.startswith(("update", "insert", "delete", "apply", "reconcile")):
                raise AssertionError(f"unexpected profile write: {name}")
            raise AttributeError(name)

    class Wardrobe:
        def get_for_user(self, *, user_id, page, page_size):
            state["owner_reads"].append(user_id)
            items = [item for item in state["wardrobe"] if item.user_id == user_id]
            start = (page - 1) * page_size
            return items[start : start + page_size], len(items)

        def get_by_id(self, *, user_id, item_id):
            for item in state["wardrobe"]:
                if str(item.id) == str(item_id):
                    return item
            return None

        def get_by_ids(self, *, user_id, item_ids):
            wanted = {str(item_id) for item_id in item_ids}
            return [item for item in state["wardrobe"] if item.user_id == user_id and str(item.id) in wanted]

        def __getattr__(self, name):
            if name in {"create", "update", "delete", "commit", "rollback"}:
                raise AssertionError(f"unexpected wardrobe write: {name}")
            raise AttributeError(name)

    class Saved:
        def get_for_user(self, *, user_id, saved_look_id):
            record = state["saved"].get(str(saved_look_id))
            if state.get("saved_owner", ALICE) != user_id:
                return None
            return record if record is not None and record.source_context in {"outfit", "daily"} else None

        def __getattr__(self, name):
            if name.startswith(("insert", "update", "delete", "commit", "rollback")):
                raise AssertionError(f"unexpected saved-look write: {name}")
            raise AttributeError(name)

    class Catalog:
        def get_by_id(self, product_id):
            return state["catalog"].get(str(product_id))

    overrides = {
        get_db: lambda: pytest.fail("no real database dependency"),
        get_current_user_id: lambda: ALICE,
        api.get_outfit_guidance_owner_repository: Owners,
        api.get_outfit_guidance_wardrobe_repository: Wardrobe,
        api.get_outfit_guidance_saved_look_repository: Saved,
        api.get_outfit_guidance_catalog_repository: Catalog,
        api.get_outfit_guidance_gate: lambda: state["gate"],
        ephemeral_rate_limit: lambda: None,
    }
    for dependency, provider in overrides.items():
        monkeypatch.setitem(app.dependency_overrides, dependency, provider)
    return TestClient(app), state


def test_guest_evaluation_has_no_owner_access_and_unknown_stays_unknown(isolated):
    client, state = isolated
    response = client.post(GUEST, json=evaluate(
        current_items=[api_item(owned=None), api_item("bottom1", "bottoms", color="black", owned=True)],
        formula_id="everyday-separates",
    ))
    assert response.status_code == 200
    body = response.json()
    assert body["customer_eligible"] is False
    assert body["overall_status"] in k11.OVERALL_STATUSES
    assert len(body["dimensions"]) == 16
    assert state["owner_reads"] == [] and state["writes"] == []
    resolved = {item["item_id"]: item for item in body["resolved_outfit_items"]}
    assert resolved["top1"]["pattern"] is None
    assert resolved["top1"]["subcategory"] is None
    assert resolved["top1"]["measurements"] == []
    ownership = {row["item_id"]: row["ownership_state"] for row in body["source_and_ownership"]}
    assert ownership["top1"] == "unknown"
    assert ownership["bottom1"] == "self_reported_owned"


def test_authenticated_owner_wardrobe_and_catalog_attributes_are_authoritative(isolated):
    client, state = isolated
    wardrobe_id = uuid4()
    catalog_id = uuid4()
    owned = wardrobe_item(item_id=wardrobe_id, category="tops", name="Owned shirt", color="green", material="wool")
    state["wardrobe"] = [owned]
    state["catalog"] = {str(catalog_id): CatalogProductRecord(
        id=catalog_id,
        title="Catalog shirt",
        category="tops",
        subcategory="shirt",
        attributes={"color": "blue", "material": "linen", "pattern": "check", "silhouette": "relaxed", "construction": ["button front"], "synthetic": True},
        price=25,
        currency="USD",
        availability=True,
    )}
    response = client.post(OWNER, json=evaluate(
        current_items=[api_item("bottom1", "bottoms")],
        references=[{"kind": "warehouse", "id": str(wardrobe_id)}, {"kind": "catalog", "id": str(catalog_id)}],
        formula_id="everyday-separates",
    ))
    assert response.status_code == 200
    resolved = {item["item_id"]: item for item in response.json()["resolved_outfit_items"]}
    assert resolved[str(wardrobe_id)]["name"] == "Owned shirt"
    assert resolved[str(wardrobe_id)]["color"] == "green"
    assert resolved[str(wardrobe_id)]["material"] == "wool"
    assert resolved[str(wardrobe_id)]["source"] == "wardrobe"
    assert resolved[str(wardrobe_id)]["owned"] is True
    assert resolved[str(catalog_id)]["source"] == "catalog"
    assert resolved[str(catalog_id)]["subcategory"] == "shirt"
    assert resolved[str(catalog_id)]["color"] == "blue"
    assert resolved[str(catalog_id)]["material"] == "linen"
    assert resolved[str(catalog_id)]["pattern"] == "check"
    assert resolved[str(catalog_id)]["silhouette"] == "relaxed"
    assert resolved[str(catalog_id)]["construction"] == ["button front"]
    assert resolved[str(catalog_id)]["price"] == 25
    assert resolved[str(catalog_id)]["currency"] == "USD"
    assert resolved[str(catalog_id)]["available"] is True


def test_cross_owner_wardrobe_and_saved_look_are_rejected(isolated):
    client, state = isolated
    foreign_wardrobe = wardrobe_item(user_id=BOB)
    state["wardrobe"] = [foreign_wardrobe]
    response = client.post(OWNER, json=evaluate(references=[{"kind": "wardrobe", "id": str(foreign_wardrobe.id)}]))
    assert response.status_code == 404

    saved_id = uuid4()
    state["saved_owner"] = BOB
    state["saved"][str(saved_id)] = SavedLookRecord(id=saved_id, look_id=None, title="x", snapshot={}, source_run_id=None, created_at=datetime.now(timezone.utc), source_context="outfit")
    response = client.post(OWNER, json=evaluate(references=[{"kind": "saved_look", "id": str(saved_id)}]))
    assert response.status_code == 404


def test_cross_owner_saved_components_and_guest_private_references_are_rejected(isolated):
    client, state = isolated
    saved_id = uuid4()
    foreign_item = wardrobe_item(user_id=BOB)
    state["saved"][str(saved_id)] = SavedLookRecord(
        id=saved_id,
        look_id=None,
        title="x",
        snapshot={"selectedItemIds": [str(foreign_item.id)]},
        source_run_id=None,
        created_at=datetime.now(timezone.utc),
        source_context="outfit",
    )
    response = client.post(OWNER, json=evaluate(references=[{"kind": "saved_outfit", "id": str(saved_id)}]))
    assert response.status_code == 404
    guest_response = client.post(GUEST, json=evaluate(references=[{"kind": "warehouse", "id": str(uuid4())}]))
    assert guest_response.status_code == 404
    assert all(user_id == ALICE for user_id in state["owner_reads"])


def test_saved_outfit_resolves_only_owner_wardrobe_and_preserves_source(isolated):
    client, state = isolated
    saved_id = uuid4()
    top_id = uuid4()
    bottom_id = uuid4()
    state["wardrobe"] = [wardrobe_item(item_id=top_id, category="tops"), wardrobe_item(item_id=bottom_id, category="bottoms")]
    state["saved"][str(saved_id)] = SavedLookRecord(id=saved_id, look_id=None, title="saved", snapshot={"selectedItemIds": [str(top_id), str(bottom_id)]}, source_run_id=None, created_at=datetime.now(timezone.utc), source_context="outfit")
    response = client.post(OWNER, json=evaluate(references=[{"kind": "saved_look", "id": str(saved_id)}], formula_id="everyday-separates"))
    assert response.status_code == 200
    items = response.json()["resolved_outfit_items"]
    assert {item["item_id"] for item in items} == {str(top_id), str(bottom_id)}
    assert all(item["source"] == "saved_outfit" for item in items)
    assert all(item["owned"] is True for item in items)


def test_reject_fabricated_ownership_price_availability_and_owner_overrides(isolated):
    client, _ = isolated
    item_id = str(uuid4())
    for extra in ({"owned": True}, {"price": 0}, {"available": True}):
        response = client.post(OWNER, json=evaluate(references=[{"kind": "warehouse", "id": item_id, **extra}]))
        assert response.status_code == 422
    for extra in ({"owner_id": str(BOB)}, {"user_id": str(BOB)}, {"customer_eligible": True}, {"synthetic_internal": True}, {"knowledge_eligibility": {"synthetic_internal": True}}, {"knowledge_grants": ["k11"]}):
        response = client.post(OWNER, json=evaluate(**extra))
        assert response.status_code == 422


def test_unknown_accessory_subtype_and_no_layering_inference(isolated):
    client, _ = isolated
    accessory = api_item("a1", "accessories", name="Accessory", subcategory=None)
    outer = api_item("jacket", "outerwear", name="Jacket", role="outer_layer")
    response = client.post(GUEST, json=evaluate(current_items=[api_item(), api_item("bottom1", "bottoms"), accessory, outer], formula_id="layered-outfit"))
    assert response.status_code == 200
    dimensions = response.json()["dimensions"]
    assert any("unresolved" in condition.casefold() for condition in dimensions["accessories"]["conditions"])
    assert not any(order in dimensions["layering"]["conditions"] for order in ("base_intermediate_outer", "intermediate_outer"))
    resolved = {item["item_id"]: item for item in response.json()["resolved_outfit_items"]}
    assert resolved["a1"]["subcategory"] is None
    assert resolved["jacket"]["properties"].get("layer_order") is None


def test_partial_inventory_retrieval_is_exposed(isolated):
    _, state = isolated
    state["wardrobe"] = [wardrobe_item(user_id=ALICE) for _ in range(3)]
    records, complete, total, pages = api._load_owner_wardrobe(ALICE, state.get("repo") or _PartialRepo())
    assert not complete and total == 3 and pages == 2 and len(records) == 1


class _PartialRepo:
    def get_for_user(self, *, user_id, page, page_size):
        return ([wardrobe_item(user_id=user_id)] if page == 1 else []), 3


def test_flexible_outfit_roles_and_knowledge_formula(isolated):
    client, _ = isolated
    response = client.post(GUEST, json=evaluate(current_items=[api_item("dress", "tops", name="Dress", role="full_body_garment", subcategory="dress")], formula_id="full-body-garment-outfit"))
    assert response.status_code == 200
    assert response.json()["missing_required_roles"] == []
    result = guidance.evaluate_knowledge_formula("everyday-separates", knowledge_eligibility=GATE)
    assert result.applicable_formula["formula_id"] == "everyday-separates"
    assert result.resolved_outfit_items == ()


def test_actual_replacement_identity_and_original_record_not_overwritten(isolated):
    client, state = isolated
    top_id = uuid4()
    replacement_id = uuid4()
    bottom_id = uuid4()
    original = wardrobe_item(item_id=top_id, category="tops", color="white")
    replacement = wardrobe_item(item_id=replacement_id, category="tops", color="blue", user_id=ALICE)
    state["wardrobe"] = [original, wardrobe_item(item_id=bottom_id, category="bottoms"), replacement]
    response = client.post(OWNER, json={
        **evaluate(references=[{"kind": "wardrobe", "id": str(top_id)}, {"kind": "warehouse", "id": str(bottom_id)}], formula_id="everyday-separates"),
        "operation": "alternative",
        "alternative": {"kind": "replacement", "alternative_id": "actual-replacement", "replaces_item_id": str(top_id), "item_reference": {"kind": "wardrobe", "id": str(replacement_id)}},
    })
    assert response.status_code == 200
    transformation = response.json()["transformation"]
    assert transformation["replaced_item_ids"] == [str(top_id)]
    assert transformation["replacement_item_ids"] == [str(replacement_id)]
    assert transformation["preserved_item_ids"] == [str(bottom_id)]
    assert original.color == "white" and original.id == top_id


def test_temporary_correction_same_record_vs_actual_replacement_and_pinned_conflict(isolated):
    client, _ = isolated
    initial = [api_item(), api_item("bottom1", "bottoms", color="black")]
    corrected = client.post(GUEST, json={**evaluate(current_items=initial, formula_id="everyday-separates"), "operation": "correct", "correction": {"item_id": "top1", "changes": {"color": "blue", "pattern": "check", "silhouette": "relaxed", "fit": "slim"}}})
    assert corrected.status_code == 200
    item = next(item for item in corrected.json()["resolved_outfit_items"] if item["item_id"] == "top1")
    assert item["item_id"] == "top1" and item["color"] == "blue"
    assert not any(item["item_id"] == "top1-new" for item in corrected.json()["resolved_outfit_items"])

    replaced = client.post(GUEST, json={**evaluate(current_items=initial, formula_id="everyday-separates"), "operation": "alternative", "alternative": {"kind": "replacement", "alternative_id": "replace", "replaces_item_id": "top1", "item": api_item("top1-new", color="blue")}})
    assert replaced.status_code == 200
    transformation = replaced.json()["transformation"]
    assert transformation["replaced_item_ids"] == ["top1"] and transformation["replacement_item_ids"] == ["top1-new"]

    pinned = client.post(GUEST, json={**evaluate(current_items=initial, formula_id="everyday-separates", pinned_item_ids=["top1"]), "operation": "alternative", "alternative": {"kind": "replacement", "alternative_id": "pinned", "replaces_item_id": "top1", "item": api_item("top1-new")}})
    assert pinned.status_code == 200
    assert pinned.json()["overall_status"] == "conflict"
    assert any("Preserved/pinned garment would change: top1" in conflict for conflict in pinned.json()["conflicts"])


def test_temporary_correction_cannot_mutate_authoritative_or_identity_or_ownership(isolated):
    client, state = isolated
    item_id = uuid4()
    authoritative = wardrobe_item(item_id=item_id, category="tops")
    state["wardrobe"] = [authoritative]
    response = client.post(OWNER, json={**evaluate(references=[{"kind": "wardrobe", "id": str(item_id)}]), "operation": "correct", "correction": {"item_id": str(item_id), "changes": {"color": "blue"}}})
    assert response.status_code == 422 and authoritative.color != "blue"
    temporary = client.post(GUEST, json={**evaluate(current_items=[api_item()]), "operation": "correct", "correction": {"item_id": "top1", "changes": {"item_id": "other", "owned": True}}})
    assert temporary.status_code == 422


def test_replacement_same_record_rejected_and_existing_identity_not_overwritten(isolated):
    client, _ = isolated
    initial = [api_item(), api_item("bottom1", "bottoms")]
    same = client.post(GUEST, json={**evaluate(current_items=initial), "operation": "alternative", "alternative": {"kind": "replacement", "alternative_id": "x", "replaces_item_id": "top1", "item": api_item("top1", color="blue")}})
    assert same.status_code == 422
    other_existing = client.post(GUEST, json={**evaluate(current_items=initial), "operation": "alternative", "alternative": {"kind": "replacement", "alternative_id": "x", "replaces_item_id": "top1", "item": api_item("bottom1")}})
    assert other_existing.status_code == 422


def test_add_remove_layer_and_accessory_transformations_and_footwear_replacement(isolated):
    client, _ = isolated
    initial = [api_item(), api_item("bottom1", "bottoms", color="black")]
    layer = api_item("jacket", "outerwear", name="Jacket", role="outer_layer")
    added = client.post(GUEST, json={**evaluate(current_items=initial, formula_id="layered-outfit"), "operation": "alternative", "alternative": {"kind": "addition", "alternative_id": "layer-add", "item": layer}}).json()["transformation"]
    assert added["added_item_ids"] == ["jacket"] and "top1" in added["preserved_item_ids"]
    removed = client.post(GUEST, json={**evaluate(current_items=[*initial, layer], formula_id="layered-outfit"), "operation": "alternative", "alternative": {"kind": "removal", "alternative_id": "layer-remove", "removes_item_id": "jacket"}}).json()["transformation"]
    assert removed["removed_item_ids"] == ["jacket"]
    accessory = api_item("watch", "accessories", name="Watch", subcategory="watch", material="metal")
    accessory_added = client.post(GUEST, json={**evaluate(current_items=initial), "operation": "alternative", "alternative": {"kind": "addition", "alternative_id": "accessory-add", "item": accessory}}).json()["transformation"]
    assert accessory_added["added_item_ids"] == ["watch"]

    shoe = api_item("shoe1", "footwear", name="Shoe", subcategory="sneakers")
    shoe2 = api_item("shoe2", "footwear", name="Other shoe", subcategory="loafers")
    footwear = client.post(GUEST, json={**evaluate(current_items=[*initial, shoe]), "operation": "alternative", "alternative": {"kind": "footwear_replacement", "alternative_id": "shoe", "replaces_item_id": "shoe1", "item": shoe2}}).json()["transformation"]
    assert footwear["replaced_item_ids"] == ["shoe1"] and footwear["replacement_item_ids"] == ["shoe2"]


def test_no_purchase_zero_budget_owned_only_and_catalog_purchase_restrictions(isolated):
    client, state = isolated
    initial = [api_item(owned=True), api_item("bottom1", "bottoms", color="black", owned=True)]
    replacement = api_item("top1-new", color="blue", owned=True)
    owned = client.post(GUEST, json={**evaluate(current_items=initial, no_purchase=True), "operation": "alternative", "alternative": {"kind": "replacement", "alternative_id": "owned", "replaces_item_id": "top1", "item": replacement}})
    assert owned.status_code == 200 and owned.json()["overall_status"] == "supported_with_conditions"
    assert owned.json()["source_and_ownership"][0]["ownership_state"] == "self_reported_owned"

    unknown_owned = client.post(GUEST, json={**evaluate(current_items=initial, no_purchase=True), "operation": "alternative", "alternative": {"kind": "replacement", "alternative_id": "unknown-owned", "replaces_item_id": "top1", "item": api_item("top1-new", owned=None)}})
    assert unknown_owned.json()["overall_status"] == "blocked"

    rejected = client.post(GUEST, json={**evaluate(current_items=initial, no_purchase=True), "operation": "alternative", "alternative": {"kind": "replacement", "alternative_id": "unowned", "replaces_item_id": "top1", "item": api_item("top1-new", owned=False)}})
    assert rejected.json()["overall_status"] in {"blocked", "conflict"}

    zero = client.post(GUEST, json=evaluate(current_items=initial, max_budget=0, no_purchase=True, min_budget=None, budget_currency=None))
    assert zero.status_code == 200
    assert not any("Budget unknown" in condition for condition in zero.json()["dimensions"]["occasion_lifestyle_practical"]["conditions"])

    zero_price = client.post(GUEST, json={**evaluate(current_items=initial, max_budget=0, budget_currency="USD"), "operation": "alternative", "alternative": {"kind": "replacement", "alternative_id": "purchase", "replaces_item_id": "top1", "item": api_item("top1-new", owned=False, price=0, currency="USD")}})
    assert zero_price.json()["overall_status"] != "supported"
    assert zero_price.json()["source_and_ownership"][0]["available"] is None

    over_zero = client.post(GUEST, json={**evaluate(current_items=initial, max_budget=0, budget_currency="USD"), "operation": "alternative", "alternative": {"kind": "replacement", "alternative_id": "over-zero", "replaces_item_id": "top1", "item": api_item("top1-new", owned=False, price=10, currency="USD")}})
    assert over_zero.json()["overall_status"] == "blocked"

    top_id = uuid4()
    bottom_id = uuid4()
    owned_alt_id = uuid4()
    catalog_id = uuid4()
    state["wardrobe"] = [wardrobe_item(item_id=top_id, category="tops", color="white"), wardrobe_item(item_id=bottom_id, category="bottoms", color="black"), wardrobe_item(item_id=owned_alt_id, category="tops", color="navy")]
    state["catalog"] = {str(catalog_id): CatalogProductRecord(id=catalog_id, title="Catalog shirt", category="tops", subcategory="shirt", attributes={"color": "blue"}, price=25, currency="USD", availability=True)}
    owner_owned = client.post(OWNER, json={
        **evaluate(references=[{"kind": "wardrobe", "id": str(top_id)}, {"kind": "wardrobe", "id": str(bottom_id)}], no_purchase=True, formula_id="everyday-separates"),
        "operation": "alternative",
        "alternative": {"kind": "replacement", "alternative_id": "owner-wardrobe", "replaces_item_id": str(top_id), "item_reference": {"kind": "wardrobe", "id": str(owned_alt_id)}},
    })
    assert owner_owned.status_code == 200
    assert owner_owned.json()["overall_status"] in {"supported", "supported_with_conditions"}
    assert any(row["item_id"] == str(owned_alt_id) and row["ownership_state"] == "verified_owned" for row in owner_owned.json()["source_and_ownership"])
    owner_catalog = client.post(OWNER, json={
        **evaluate(references=[{"kind": "wardrobe", "id": str(top_id)}, {"kind": "wardrobe", "id": str(bottom_id)}], no_purchase=True, formula_id="everyday-separates"),
        "operation": "alternative",
        "alternative": {"kind": "replacement", "alternative_id": "owner-catalog", "replaces_item_id": str(top_id), "item_reference": {"kind": "catalog", "id": str(catalog_id)}},
    })
    assert owner_catalog.json()["overall_status"] == "blocked"


def test_unknown_price_currency_availability_and_incompatible_currency(isolated):
    client, _ = isolated
    initial = [api_item(owned=True), api_item("bottom1", "bottoms", color="black", owned=True)]
    unknown = client.post(GUEST, json={**evaluate(current_items=initial, max_budget=50, budget_currency="USD"), "operation": "alternative", "alternative": {"kind": "replacement", "alternative_id": "unknown", "replaces_item_id": "top1", "item": api_item("top1-new", owned=False, price=None, currency=None)}}).json()
    assert unknown["overall_status"] in {"needs_information", "blocked", "conflict"}
    assert not unknown["overall_status"] == "supported"
    joined = "\n".join(unknown["conflicts"] + unknown["blocked"] + unknown["limitations"])
    assert "unknown price" in joined.casefold() or "unknown" in joined.casefold()

    incompatible = client.post(GUEST, json={**evaluate(current_items=initial, max_budget=50, budget_currency="USD"), "operation": "alternative", "alternative": {"kind": "replacement", "alternative_id": "currency", "replaces_item_id": "top1", "item": api_item("top1-new", owned=False, price=10, currency="EUR")}}).json()
    assert any("currency" in conflict.casefold() for conflict in incompatible["conflicts"] + incompatible["blocked"] + incompatible["limitations"])

    unavailable = client.post(GUEST, json={**evaluate(current_items=initial), "operation": "alternative", "alternative": {"kind": "replacement", "alternative_id": "unavailable", "replaces_item_id": "top1", "item": api_item("top1-new", owned=False, available=False, price=1, currency="USD")}}).json()
    assert unavailable["overall_status"] in {"blocked", "conflict"}


def test_alternative_complete_outfit_reevaluation_and_no_alternative(isolated):
    client, _ = isolated
    initial = [api_item(color="white"), api_item("bottom1", "bottoms", color="black")]
    result = client.post(GUEST, json={**evaluate(current_items=initial, formula_id="everyday-separates"), "operation": "alternative", "alternative": {"kind": "replacement", "alternative_id": "x", "replaces_item_id": "top1", "item": api_item("top1-new", color="red", material="silk", silhouette="relaxed")}}).json()
    revised = result["alternatives"][0]["evaluation"]
    assert revised is not None
    assert any(item["color"] == "red" for item in revised["resolved_outfit_items"])
    assert any(item["item_id"] == "bottom1" for item in revised["resolved_outfit_items"])
    for key in ("outfit_color_coordination", "material_texture_pattern", "fit_silhouette_proportion", "occasion_lifestyle_practical", "evidence_confidence_limitations"):
        assert key in revised["dimensions"]
    none = client.post(GUEST, json={**evaluate(current_items=initial), "operation": "alternative", "alternative": {"kind": "no_alternative", "alternative_id": "none"}}).json()
    assert none["overall_status"] == "no_alternative"
    assert none["transformation"]["added_item_ids"] == [] and none["transformation"]["removed_item_ids"] == []


def test_actual_user_model_consumption_vs_projection_and_temporary_scope(isolated):
    client, state = isolated
    state["profile"] = profile(preferences={
        "explicit_style_preferences": {"preferredColors": ["navy"], "dislikedColors": ["red"], "preferredMaterials": ["cotton"], "preferredPatterns": ["check"]},
        "preferred_fits": ["relaxed"],
        "preferred_fits_by_category": {"tops": "slim"},
        "appearanceBoundaries": "Please ask about private context.",
        "practicalRestrictions": "Some uninterpreted restriction.",
    }, style_profile={"style_type": "minimalist"})
    response = client.post(OWNER, json=evaluate(current_items=[api_item(), api_item("bottom1", "bottoms")], practical_restrictions="Only today.", appearance_boundaries="Temporary boundary.", temporary_requirements=["Only today requirement"], occasion="office"))
    assert response.status_code == 200
    rows = {row["field"]: row for row in response.json()["information_consumption"]}
    assert rows["preferred_colors"]["consumption"] == "actually_consumed" and rows["preferred_colors"]["available"]
    assert rows["preferred_fits"]["consumption"] == "actually_consumed"
    assert rows["preferred_fits_by_category"]["consumption"] == "actually_consumed"
    assert rows["preferred_materials"]["consumption"] == "actually_consumed"
    assert rows["preferred_patterns"]["consumption"] == "actually_consumed"
    assert rows["practical_restrictions"]["consumption"] == "provided_uninterpreted"
    assert rows["appearance_boundaries"]["consumption"] == "provided_uninterpreted"
    assert rows["source"]["consumption"] == "projected_context_only"
    assert state["profile"].preferences.get("preferred_fits") == ["relaxed"]


def test_valid_invalid_and_unrelated_clarification_answers(isolated):
    client, _ = isolated
    initial = evaluate(current_items=[api_item(), api_item("bottom1", "bottoms", color="black")], formula_id="everyday-separates")
    first = client.post(GUEST, json=initial)
    question = next(q for q in first.json()["clarification_questions"] if q["question_id"] == "which_garment_unchanged")
    valid_value = "top1"
    answered = client.post(GUEST, json={**initial, "operation": "answer", "answer": {"question_id": question["question_id"], "value": valid_value}})
    assert answered.status_code == 200
    for key, value in (("not-a-question", "x"), (question["question_id"], ""), (question["question_id"], "not-an-option")):
        bad = client.post(GUEST, json={**initial, "operation": "answer", "answer": {"question_id": key, "value": value or "x"}})
        if key == question["question_id"] and value == "":
            assert bad.status_code == 422
        else:
            assert bad.status_code == 422 or bad.status_code == 409


def test_default_knowledge_unavailable_and_isolated_internal_fixture(isolated):
    client, state = isolated
    payload = evaluate(current_items=[api_item(), api_item("bottom1", "bottoms")])
    state["gate"] = None
    response = client.post(GUEST, json=payload)
    assert response.status_code == 503
    body = response.json()
    assert body["overall_status"] == "knowledge_unavailable"
    assert body["customer_eligible"] is False
    assert len(body["dimensions"]) == 16
    assert body["learning_boundary"]["writes"] == 0

    for flag in ({"customer_eligible": True}, {"synthetic_internal": True}, {"knowledge_grants": ["k11.1"]}, {"internal_fixture": True}):
        rejected = client.post(GUEST, json={**payload, **flag})
        assert rejected.status_code == 422

    state["gate"] = k11.KnowledgeEligibility.internal()
    allowed = client.post(GUEST, json=payload)
    assert allowed.status_code == 200
    assert allowed.json()["knowledge_eligibility"]["synthetic_internal"] is True
    assert allowed.json()["knowledge_eligibility"]["customer_eligible"] is False


def test_missing_essential_and_optional_unavailable_knowledge():
    subject = k11.K11_SUBJECTS[0]
    doc_id = k11.outfit_access.SUBJECT_RULES[subject]
    essential_claim = "complete-outfit-not-fixed-slots"
    optional_doc = k11.outfit_access.SUBJECT_RULES["accessories"]
    optional_claim = "conditional-examples"

    # Evaluate through the actual evaluator using the cached default_index() (no evaluation_index override).
    missing_essential = k11.evaluate_complete_outfit(k11.CompleteOutfitRequest(
        current_items=(top(), bottom()),
        formula_id="everyday-separates",
        knowledge_eligibility=replace(GATE, unavailable_claim_ids=frozenset({(doc_id, essential_claim)})),
    ))
    assert missing_essential.overall_status == "knowledge_unavailable"
    assert missing_essential.dimensions[subject].status == "knowledge_unavailable"

    stale_essential = k11.evaluate_complete_outfit(k11.CompleteOutfitRequest(
        current_items=(top(), bottom()),
        formula_id="everyday-separates",
        knowledge_eligibility=replace(GATE, stale_doc_ids=frozenset({doc_id})),
    ))
    assert stale_essential.overall_status == "knowledge_unavailable"
    assert stale_essential.dimensions[subject].status == "knowledge_unavailable"

    optional_unavailable = k11.evaluate_complete_outfit(k11.CompleteOutfitRequest(
        current_items=(top(), bottom()),
        formula_id="everyday-separates",
        knowledge_eligibility=replace(GATE, unavailable_claim_ids=frozenset({(optional_doc, optional_claim)})),
    ))
    assert optional_unavailable.overall_status in {"supported", "supported_with_conditions"}
    assert optional_unavailable.dimensions[subject].status in {"supported", "supported_with_conditions"}
    assert not any(ref.get("claim_id") == optional_claim for ref in optional_unavailable.dimensions["accessories"].claim_refs)


def test_no_persistent_learning_writes(isolated):
    client, state = isolated
    response = client.post(GUEST, json={**evaluate(current_items=[api_item(), api_item("bottom1", "bottoms")]), "operation": "answer", "answer": {"question_id": "which_garment_unchanged", "value": "top1"}})
    assert response.status_code == 200
    assert response.json()["learning_boundary"]["writes"] == 0
    assert response.json()["learning_boundary"]["persisted"] is False
    assert state["writes"] == []


def test_home_discovery_dream_ai_stylist_outfit_builder_wardrobe_profile_vto_and_saved_adapters(isolated):
    owned_top = wardrobe_item(category="tops", item_id=uuid4())
    owned_bottom = wardrobe_item(category="bottoms", item_id=uuid4())
    owned = [owned_top, owned_bottom]
    eligibility = GATE
    recommendation = type("Recommendation", (), {"components": [type("Component", (), {"id": str(owned_top.id)})(), type("Component", (), {"id": str(owned_bottom.id)})()], "occasion": "office"})()
    home = guidance.evaluate_today(recommendation, wardrobe=owned, knowledge_eligibility=eligibility)
    assert set(home.dimensions) == set(k11.K11_SUBJECTS)
    assert len(home.dimensions) == 16

    top_look = LookItem(item_id=uuid4(), source="catalog", title="Shirt", category="tops", color="white", material="cotton", price=10, currency="USD", available=True) if "available" in LookItem.__dataclass_fields__ else LookItem(item_id=uuid4(), source="catalog", title="Shirt", category="tops", color="white", material="cotton", price=10, currency="USD")
    bottom_look = LookItem(item_id=uuid4(), source="catalog", title="Trousers", category="bottoms", color="black", material="cotton", price=20, currency="USD")
    discovery = guidance.evaluate_discovery([top_look, bottom_look], knowledge_eligibility=eligibility)
    assert len(discovery.dimensions) == 16
    complete = guidance.evaluate_complete_look(type("Look", (), {"slots": {"top": top_look, "bottom": bottom_look}, "target_occasion": "office", "target_aesthetic": "minimalist"})(), knowledge_eligibility=eligibility)
    assert len(complete.dimensions) == 16
    dream = guidance.evaluate_dream_outfit([api_item(owned=False, price=1, currency="USD"), api_item("bottom1", "bottoms", color="black", owned=False, price=1, currency="USD")], knowledge_eligibility=eligibility)
    assert all(item["owned"] is False for item in dream.resolved_outfit_items)
    assert all(item["price"] is None for item in dream.resolved_outfit_items)
    assert all(row["ownership_state"] == "illustrative" for row in guidance.project(dream)["source_and_ownership"])

    components = [{"item_id": "top1", "category": "tops", "color": "white", "owned": True}, {"item_id": "bottom1", "category": "bottoms", "color": "black", "owned": True}]
    stylist = guidance.evaluate_ai_stylist(type("Outfit", (), {"components": components, "selected_occasion": "office"})(), knowledge_eligibility=eligibility)
    builder = guidance.evaluate_outfit_builder(type("Outfit", (), {"components": components, "selected_occasion": "office"})(), knowledge_eligibility=eligibility)
    assert stylist.overall_status in k11.OVERALL_STATUSES
    assert len(stylist.dimensions) == len(builder.dimensions) == 16
    assert len(guidance.evaluate_wardrobe_item(owned_top, wardrobe=owned, knowledge_eligibility=eligibility).dimensions) == 16

    profile_value = profile(preferences={"explicit_style_preferences": {"preferredColors": ["white"]}})
    consumed = guidance.evaluate_profile(profile_value, items=[top(), bottom()], wardrobe=owned, knowledge_eligibility=eligibility, formula_id="everyday-separates")
    rows = {row["field"]: row for row in consumed.information_consumption}
    assert rows["preferred_colors"]["available"]
    vto = guidance.evaluate_vto(type("Vto", (), {"garment_ids": [str(owned_top.id)]})(), wardrobe=owned, knowledge_eligibility=eligibility)
    assert any("not simulation coverage" in limitation for limitation in vto.limitations)
    saved = guidance.evaluate_saved_look([top(), bottom()], saved_look_id="saved1", knowledge_eligibility=eligibility, formula_id="everyday-separates")
    assert len(saved.dimensions) == 16


def test_profile_learning_controls_and_source_distinctions_no_db_or_flutter(isolated):
    _, state = isolated
    original = replace(GATE)
    result = guidance.evaluate_items([top()], profile={"preferences": {"learning_controls": {"enabled": False}}}, knowledge_eligibility=original, formula_id="everyday-separates")
    assert result.learning_boundary["writes"] == 0
    assert state["writes"] == []
