"""Focused regression tests for Batch 03 feature functionality fixes."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from app.api.routers.published_catalogue import list_published_catalogue


def test_list_published_catalogue_paginates_after_eligibility_filter() -> None:
    """W04-C: ineligible rows must not shrink a customer page below `limit`."""
    ineligible = SimpleNamespace(id="inelig-1", eligible=False)
    eligible_1 = SimpleNamespace(id="elig-1", eligible=True)
    eligible_2 = SimpleNamespace(id="elig-2", eligible=True)

    db = MagicMock()
    db.execute.return_value.scalars.return_value.all.return_value = [
        ineligible,
        eligible_1,
        eligible_2,
    ]

    with (
        patch(
            "app.api.routers.published_catalogue.is_entry_customer_eligible",
            side_effect=lambda _db, row: row.eligible,
        ),
        patch(
            "app.api.routers.published_catalogue.serialize_entry_detail",
            side_effect=lambda _db, row, **_kwargs: {"id": row.id},
        ),
    ):
        page1 = list_published_catalogue(
            family=None,
            category=None,
            subcategory=None,
            q=None,
            limit=1,
            offset=0,
            db=db,
        )
        page2 = list_published_catalogue(
            family=None,
            category=None,
            subcategory=None,
            q=None,
            limit=1,
            offset=1,
            db=db,
        )

    assert page1["items"] == [{"id": "elig-1"}]
    assert page1["count"] == 1
    assert page1["limit"] == 1
    assert page1["offset"] == 0
    assert page2["items"] == [{"id": "elig-2"}]
    assert page2["count"] == 1
    assert page2["limit"] == 1
    assert page2["offset"] == 1
