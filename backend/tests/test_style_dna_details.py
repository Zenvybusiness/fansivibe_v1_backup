"""Pure tests for the Style DNA detail JSONB contract."""

from __future__ import annotations

import pytest

from app.api.errors import ApiError
from app.domain import style_dna_details as details


def test_sparse_merge_preserves_omitted_and_records_removal() -> None:
    current = {"hairCondition": "Dry", "eyeColour": "brown"}
    merged = details.merge_details(
        current,
        {"hairCondition": None, "fitDifficulties": "Shoulders tight"},
    )
    assert merged == {
        "hairCondition": None,
        "eyeColour": "brown",
        "fitDifficulties": "Shoulders tight",
    }


def test_values_are_trimmed() -> None:
    merged = details.merge_details({}, {"hairCondition": "  Dry ends  "})
    assert merged["hairCondition"] == "Dry ends"


@pytest.mark.parametrize(
    "patch",
    [
        {"hairCondition": "   "},
        {"unknownField": "x"},
        {"eyeColour": "x" * 101},
        {"groomingRoutine": 3},
    ],
)
def test_invalid_values_are_rejected(patch: dict) -> None:
    with pytest.raises(ApiError):
        details.merge_details({}, patch)

def test_weight_is_canonical_kilograms_and_validated() -> None:
    assert details.merge_details({}, {"weightKg": 72.5})["weightKg"] == 72.5
    with pytest.raises(ApiError):
        details.merge_details({}, {"weightKg": 0})
    with pytest.raises(ApiError):
        details.merge_details({}, {"weightKg": True})
