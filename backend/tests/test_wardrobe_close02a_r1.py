"""WD-CLOSE-02A-R1 focused offline checks.

Covers the migration source definitions, ORM consistency, attribute envelope
validation/merge precedence and secondary-classification rules. No database is
required and no migration is executed.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest

from app.api.errors import ApiError
from app.api.schemas.wardrobe import GarmentAttributes
from app.application.wardrobe import AddWardrobeItem, UpdateWardrobeItem
from app.domain.garment_attributes import (
    AttributeEnvelopeError,
    merge_attribute_envelopes,
    validate_attribute_envelope,
)
from app.domain.garment_classification import (
    ClassificationError,
    reconcile_primary_change,
    validate_secondary_categories,
)
from app.domain.ports.repositories import WardrobeItemRecord

VERSIONS = Path(__file__).resolve().parents[1] / "alembic" / "versions"
MIGRATION = VERSIONS / "0046_wardrobe_close02a_r1.py"


def _record(**overrides) -> WardrobeItemRecord:
    now = datetime.now(timezone.utc)
    base = dict(
        id=uuid4(),
        user_id=uuid4(),
        name="Linen Dress",
        category="one_piece",
        color="brown",
        material=None,
        is_favorite=False,
        image_ref=None,
        created_at=now,
        updated_at=now,
    )
    base.update(overrides)
    return WardrobeItemRecord(**base)


class _Repo:
    def __init__(self, record: WardrobeItemRecord) -> None:
        self.record = record
        self.created: dict | None = None
        self.updated: dict | None = None

    def get_by_id(self, *, user_id, item_id):
        return self.record if self.record.id == item_id else None

    def create(self, **kwargs):
        self.created = kwargs
        return self.record

    def update(self, **kwargs):
        self.updated = kwargs
        return self.record

    def commit(self) -> None:
        pass

    def rollback(self) -> None:
        pass


# --- migration and model consistency ---------------------------------------


def test_migration_is_the_single_head_after_0045():
    revisions: dict[str, str | None] = {}
    for path in VERSIONS.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        revision = None
        down = None
        for line in text.splitlines():
            if line.startswith("revision ="):
                revision = line.split("=", 1)[1].strip().strip("\"'")
            elif line.startswith("down_revision ="):
                raw = line.split("=", 1)[1].strip()
                if raw.startswith("("):
                    down = None
                else:
                    down = raw.strip("\"'")
        if revision is not None:
            revisions[revision] = down
    heads = [rev for rev in revisions if rev not in set(revisions.values())]
    assert heads == ["0050"]
    assert revisions["0046"] == "0045"
    assert revisions["0047"] == "0046"
    assert revisions["0048"] == "0047"
    assert revisions["0050"] == "0049"
    assert revisions["0049"] == "0048"


def test_migration_defines_reference_data_and_nullable_columns():
    text = MIGRATION.read_text(encoding="utf-8")
    assert "'brown', 'Brown'" in text
    assert "'one_piece', 'One-piece'" in text
    assert 'op.add_column' in text
    assert '"attributes"' in text
    assert '"secondary_categories"' in text
    assert "nullable=True" in text
    assert "Refusing to drop wardrobe_items.attributes" in text


def test_orm_model_matches_migration_columns():
    from app.infrastructure.db.models import WardrobeItems

    columns = WardrobeItems.__table__.columns
    assert "attributes" in columns
    assert "secondary_categories" in columns
    assert columns["attributes"].nullable is True
    assert columns["secondary_categories"].nullable is True


def test_existing_record_construction_remains_compatible():
    record = _record()
    assert record.attributes is None
    assert record.secondary_categories is None


# --- attribute envelope -----------------------------------------------------


def _envelope(**attributes):
    return {"version": 1, **attributes}


def test_valid_envelope_normalizes_values():
    envelope = validate_attribute_envelope(
        _envelope(
            pattern={"value": "Striped", "source": "ai_estimated", "confidence": 0.4},
            sleeve={"value": "Long", "source": "customer_confirmed"},
            secondaryColors={"value": ["Cream", "Olive"], "source": "customer_provided"},
        )
    )
    assert envelope["pattern"]["value"] == "Striped"
    assert envelope["pattern"]["confidence"] == 0.4
    assert envelope["sleeve"]["confidence"] is None
    assert envelope["secondaryColors"]["value"] == ["cream", "olive"]


def test_measurement_attribute_contract_is_backward_compatible_and_customer_provenanced():
    envelope = GarmentAttributes.model_validate({
        "measurements": [{
            "point": "chest", "value": 102.0, "unit": "cm", "definition": "circumference",
            "source": "customer_confirmed", "verificationStatus": "customer_reported",
            "measuredAt": "2026-12-20T10:00:00Z", "variantId": "owned-shirt-size-m",
        }],
        "construction": {"value": ["woven", "lined"], "source": "customer_confirmed"},
        "stretch": {"value": False, "source": "customer_provided"},
        "easeRequirements": [{
            "point": "chest", "minimum": 6.0, "maximum": 14.0, "unit": "cm",
            "source": "customer_provided", "verificationStatus": "customer_reported",
        }],
    }).to_envelope()
    assert validate_attribute_envelope(envelope)["measurements"][0]["variantId"] == "owned-shirt-size-m"
    assert validate_attribute_envelope(envelope)["stretch"]["value"] is False
    assert validate_attribute_envelope(envelope)["easeRequirements"][0]["maximum"] == 14
    with pytest.raises(AttributeEnvelopeError, match="invalid value"):
        validate_attribute_envelope({"version": 1, "measurements": [{
            "point": "chest", "value": 102, "unit": "cm", "definition": "circumference",
            "source": "ai_estimated", "verificationStatus": "verified_measurement",
        }]})


@pytest.mark.parametrize(
    "envelope",
    [
        {"version": 2},
        _envelope(unknownKey={"value": "x", "source": "unknown"}),
        _envelope(pattern={"value": "x", "source": "made_up"}),
        _envelope(pattern={"value": "x", "source": "customer_confirmed", "confidence": 0.5}),
        _envelope(pattern={"value": 0.9, "source": "ai_estimated", "confidence": 0.5}),
        _envelope(pattern={"value": "x", "source": "ai_estimated", "confidence": 2}),
        _envelope(pattern={"value": "x", "source": "unknown"}),
        _envelope(pattern={"value": None, "source": "ai_estimated"}),
        _envelope(secondaryColors={"value": ["a", "a"], "source": "unknown"}),
    ],
)
def test_invalid_envelopes_are_rejected(envelope):
    with pytest.raises(AttributeEnvelopeError):
        validate_attribute_envelope(envelope)


def test_ai_never_overwrites_customer_confirmed():
    existing = _envelope(
        pattern={"value": "solid", "source": "customer_confirmed"}
    )
    merged = merge_attribute_envelopes(
        existing,
        _envelope(pattern={"value": "striped", "source": "ai_estimated"}),
    )
    assert merged["pattern"]["value"] == "solid"


def test_customer_correction_replaces_ai_and_preserves_unrelated():
    existing = _envelope(
        pattern={"value": "solid", "source": "ai_estimated"},
        length={"value": "maxi", "source": "customer_confirmed"},
    )
    merged = merge_attribute_envelopes(
        existing,
        _envelope(pattern={"value": "striped", "source": "customer_provided"}),
    )
    assert merged["pattern"]["value"] == "striped"
    assert merged["length"]["value"] == "maxi"


def test_explicit_clear_removes_only_that_attribute():
    existing = _envelope(
        pattern={"value": "solid", "source": "ai_estimated"},
        length={"value": "maxi", "source": "customer_confirmed"},
    )
    merged = merge_attribute_envelopes(
        existing,
        _envelope(pattern={"value": None, "source": "unknown"}),
    )
    assert "pattern" not in merged
    assert merged["length"]["value"] == "maxi"


# --- use cases --------------------------------------------------------------


def _create(repo, **kwargs):
    return AddWardrobeItem(wardrobe=repo)(
        user_id=repo.record.user_id,
        name="Linen Dress",
        category="one_piece",
        color="brown",
        material=None,
        isFavorite=False,
        **kwargs,
    )


def test_client_cannot_claim_ai_provenance():
    repo = _Repo(_record())
    with pytest.raises(ApiError) as exc:
        _create(
            repo,
            attributes=_envelope(
                pattern={"value": "striped", "source": "ai_estimated"}
            ),
        )
    assert exc.value.status_code == 422


def test_server_extraction_may_record_ai_provenance():
    repo = _Repo(_record())
    _create(
        repo,
        attributes=_envelope(pattern={"value": "striped", "source": "ai_estimated"}),
        allow_ai_provenance=True,
    )
    assert repo.created["attributes"]["pattern"]["source"] == "ai_estimated"


def test_create_persists_secondary_classifications():
    repo = _Repo(_record())
    _create(repo, secondary_categories=["outerwear", "footwear"])
    assert repo.created["secondary_categories"] == ["outerwear", "footwear"]


def test_primary_cannot_repeat_as_secondary():
    repo = _Repo(_record())
    with pytest.raises(ApiError) as exc:
        _create(repo, secondary_categories=["one_piece"])
    assert exc.value.status_code == 422


def test_duplicate_and_unknown_secondary_rejected():
    with pytest.raises(ClassificationError):
        validate_secondary_categories("tops", ["outerwear", "outerwear"])
    with pytest.raises(ClassificationError):
        validate_secondary_categories("tops", ["hats"])


def test_update_omitted_attributes_are_preserved():
    record = _record(
        attributes=_envelope(pattern={"value": "solid", "source": "customer_confirmed"})
    )
    repo = _Repo(record)
    UpdateWardrobeItem(wardrobe=repo)(
        user_id=record.user_id,
        item_id=record.id,
        name=None,
        category=None,
        color=None,
        material=None,
        isFavorite=None,
        attributes=_envelope(length={"value": "maxi", "source": "customer_provided"}),
        attributes_set=True,
    )
    stored = repo.updated["attributes"]
    assert stored["pattern"]["value"] == "solid"
    assert stored["length"]["value"] == "maxi"


def test_update_explicit_null_clears_the_envelope():
    record = _record(attributes=_envelope(pattern={"value": "solid", "source": "ai_estimated"}))
    repo = _Repo(record)
    UpdateWardrobeItem(wardrobe=repo)(
        user_id=record.user_id,
        item_id=record.id,
        name=None,
        category=None,
        color=None,
        material=None,
        isFavorite=None,
        attributes=None,
        attributes_set=True,
    )
    assert repo.updated["attributes_set"] is True
    assert repo.updated["attributes"] is None


def test_primary_change_reconciles_secondary_membership():
    record = _record(category="tops", secondary_categories=["outerwear", "one_piece"])
    repo = _Repo(record)
    UpdateWardrobeItem(wardrobe=repo)(
        user_id=record.user_id,
        item_id=record.id,
        name=None,
        category="one_piece",
        color=None,
        material=None,
        isFavorite=None,
    )
    assert repo.updated["secondary_categories_set"] is True
    assert repo.updated["secondary_categories"] == ["outerwear"]


def test_primary_change_helper_does_not_invent_membership():
    assert reconcile_primary_change("outerwear", ["outerwear", "footwear"]) == ["footwear"]
    assert reconcile_primary_change("outerwear", None) is None
