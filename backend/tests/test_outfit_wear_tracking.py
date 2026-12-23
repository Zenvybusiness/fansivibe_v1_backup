"""OUT-03 unit checks for saved-outfit wear attribution and migration."""

from __future__ import annotations

import importlib.util
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import pytest

from app.api.errors import ApiError
from app.application.wardrobe import LogWearEvents
from app.domain.ports.repositories import SavedLookRecord, WearEventRecord, WearGroupRecord


class FakeSavedLooks:
    def __init__(self, record=None):
        self.record = record
        self.requests = []

    def get_for_user(self, *, user_id, saved_look_id):
        self.requests.append((user_id, saved_look_id))
        if self.record is not None and self.record.id == saved_look_id:
            return self.record
        return None


class FakeWardrobe:
    def __init__(self, item_ids):
        self.item_ids = set(item_ids)

    def get_by_id(self, *, user_id, item_id):
        return object() if item_id in self.item_ids else None


class FakeGroups:
    def __init__(self):
        self.groups = []
        self.commits = 0
        self.rollbacks = 0

    def get_by_idempotency(self, *, user_id, idempotency_key):
        return next(
            (
                g
                for g in self.groups
                if g.user_id == user_id and g.idempotency_key == idempotency_key
            ),
            None,
        )

    def create_group(self, *, user_id, idempotency_key, item_ids, worn_at, saved_look_id=None):
        group = WearGroupRecord(
            id=uuid4(),
            user_id=user_id,
            idempotency_key=idempotency_key,
            item_ids=item_ids,
            worn_at=worn_at,
            created_at=datetime.now(timezone.utc),
            saved_look_id=saved_look_id,
        )
        self.groups.append(group)
        return group

    def outfit_wear_stats(self, *, user_id, saved_look_ids):
        result = {}
        for saved_look_id in saved_look_ids:
            matching = [
                g
                for g in self.groups
                if g.user_id == user_id and g.saved_look_id == saved_look_id
            ]
            if matching:
                result[saved_look_id] = (
                    len(matching),
                    max(g.worn_at for g in matching),
                )
        return result

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1


class FakeWears:
    def __init__(self):
        self.rows = []

    def log(self, *, user_id, wardrobe_item_id, worn_at, wear_group_id, idempotency_key):
        row = WearEventRecord(
            id=uuid4(),
            user_id=user_id,
            wardrobe_item_id=wardrobe_item_id,
            worn_at=worn_at,
            wear_group_id=wear_group_id,
            idempotency_key=idempotency_key,
            created_at=datetime.now(timezone.utc),
        )
        self.rows.append(row)
        return row

    def get_by_idempotency(self, *, user_id, idempotency_key):
        return [
            row
            for row in self.rows
            if row.user_id == user_id and row.idempotency_key == idempotency_key
        ]


def _use_case(item_ids, saved_look=None):
    if isinstance(saved_look, dict):
        saved_look = SavedLookRecord(
            id=saved_look["id"],
            look_id=None,
            title="Saved outfit",
            snapshot=saved_look["snapshot"],
            source_run_id=None,
            created_at=datetime.now(timezone.utc),
            source_context=saved_look["source_context"],
        )
    saved_looks = FakeSavedLooks(saved_look)
    wardrobe = FakeWardrobe(item_ids)
    groups = FakeGroups()
    wears = FakeWears()
    case = LogWearEvents(
        wardrobe=wardrobe,
        wears=wears,
        groups=groups,
        saved_looks=saved_looks,
    )
    return case, groups, wears, saved_looks


def test_exact_saved_outfit_attribution_replays_and_conflicts():
    user_id = uuid4()
    saved_look_id = uuid4()
    a, b = uuid4(), uuid4()
    look = {
        "id": saved_look_id,
        "source_context": "outfit",
        "snapshot": {"selectedItemIds": sorted([str(b), str(a)])},
    }
    case, groups, wears, saved_looks = _use_case([a, b], look)
    first, created = case(
        user_id=user_id,
        item_ids=[b, a],
        worn_at=None,
        idempotency_key="wear-outfit-1",
        saved_look_id=saved_look_id,
    )
    assert created is True
    assert len(first) == 2
    assert groups.groups[0].saved_look_id == saved_look_id
    stats = groups.outfit_wear_stats(user_id=user_id, saved_look_ids=[saved_look_id])
    assert stats[saved_look_id][0] == 1
    assert groups.commits == 1

    replay, created = case(
        user_id=user_id,
        item_ids=[a, b],
        worn_at=None,
        idempotency_key="wear-outfit-1",
        saved_look_id=saved_look_id,
    )
    assert created is False
    assert len(replay) == 2
    assert len(wears.rows) == 2
    assert len(saved_looks.requests) == 1

    with pytest.raises(ApiError) as exc:
        case(
            user_id=user_id,
            item_ids=[a, b],
            worn_at=None,
            idempotency_key="wear-outfit-1",
            saved_look_id=None,
        )
    assert exc.value.status_code == 409


def test_explicit_attribution_rejects_mismatch_foreign_and_non_outfit():
    user_id = uuid4()
    saved_look_id = uuid4()
    a, b = uuid4(), uuid4()
    look = {
        "id": saved_look_id,
        "source_context": "outfit",
        "snapshot": {"selectedItemIds": [str(a), str(b)]},
    }
    case, groups, _, _ = _use_case([a, b], look)

    with pytest.raises(ApiError) as exc:
        case(
            user_id=user_id,
            item_ids=[a],
            worn_at=None,
            idempotency_key="wear-partial-1",
            saved_look_id=saved_look_id,
        )
    assert exc.value.status_code == 422
    assert groups.groups == []

    with pytest.raises(ApiError) as exc:
        case(
            user_id=user_id,
            item_ids=[a, b],
            worn_at=None,
            idempotency_key="wear-foreign-1",
            saved_look_id=uuid4(),
        )
    assert exc.value.status_code == 404

    grooming = {**look, "source_context": "grooming"}
    case2, groups2, _, _ = _use_case([a, b], grooming)
    with pytest.raises(ApiError) as exc:
        case2(
            user_id=user_id,
            item_ids=[a, b],
            worn_at=None,
            idempotency_key="wear-grooming-1",
            saved_look_id=saved_look_id,
        )
    assert exc.value.status_code == 422
    assert groups2.groups == []

    case3, groups3, _, _ = _use_case([a, b], look)
    records, created = case3(
        user_id=user_id,
        item_ids=[a, b],
        worn_at=None,
        idempotency_key="wear-plain-1",
    )
    assert created is True
    assert groups3.groups[0].saved_look_id is None


def test_migration_0049_adds_nullable_fk_index_and_guards_downgrade():
    path = Path(__file__).resolve().parents[1] / "alembic/versions/0049_saved_outfit_wear.py"
    spec = importlib.util.spec_from_file_location("migration_0049", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.revision == "0049"
    assert module.down_revision == "0048"

    with patch.object(module, "op") as op:
        module.upgrade()
        op.add_column.assert_called_once()
        assert op.add_column.call_args.args[1].name == "saved_look_id"
        op.create_foreign_key.assert_called_once()
        assert op.create_foreign_key.call_args.kwargs["ondelete"] == "SET NULL"
        op.create_index.assert_called_once()

    with patch.object(module, "op") as op:
        bind = op.get_bind.return_value
        bind.execute.return_value.first.return_value = (1,)
        with pytest.raises(RuntimeError):
            module.downgrade()
        op.drop_index.assert_not_called()
        bind.execute.return_value.first.return_value = None
        module.downgrade()
        op.drop_index.assert_called_once()
        op.drop_constraint.assert_called_once()
        op.drop_column.assert_called_once()
