import pytest
from pydantic import ValidationError

from app.api.schemas.users import PracticalConstraintsPatch
from tests.test_current_hair_beard import profile_client  # noqa: F401


def write(client, version, **patch):
    return client.patch("/v1/users/me", json={
        "expectedVersion": version, "practicalConstraints": patch,
    })


def test_atomic_budget_and_time_lifecycle(profile_client):
    client, identity, owner, other, owners = profile_client
    route = "/v1/users/me"
    legacy = client.patch(route, json={"maxBudget": 125.5}).json()
    assert legacy["preferences"]["maxBudget"] == 125.5
    assert "budgetCurrency" not in legacy["preferences"]
    assert legacy["budgetCurrencyOptions"]["INR"] == "Indian rupee"
    assert write(client, 2, minBudget=0).status_code == 422
    assert write(client, 2, budgetCurrency="USD").status_code == 422
    saved = write(client, 2, minBudget=0, maxBudget=125.5, budgetCurrency=" usd ",
                  dailyStylingMinutes=0, weeklyMaintenanceMinutes=10080).json()
    assert saved["version"] == 3
    for key, value in {"minBudget": 0, "maxBudget": 125.5, "budgetCurrency": "USD",
                       "dailyStylingMinutes": 0, "weeklyMaintenanceMinutes": 10080}.items():
        assert saved["preferences"][key] == value
    assert write(client, 3, budgetCurrency="usd").json() == saved
    assert write(client, 3, budgetCurrency="EUR", minBudget=0).status_code == 422
    assert write(client, 3, budgetCurrency=None).status_code == 422
    assert write(client, 3, minBudget=126, weeklyMaintenanceMinutes=1).status_code == 422
    assert client.get(route).json() == saved
    equal = write(client, 3, minBudget=125.5).json()
    assert equal["version"] == 4
    assert client.patch(route, json={"maxBudget": 125}).status_code == 422
    assert write(client, 3, dailyStylingMinutes=8).status_code == 409
    cleared = write(client, 4, minBudget=None, budgetCurrency=None, dailyStylingMinutes=None).json()
    assert cleared["preferences"]["maxBudget"] == 125.5
    assert cleared["preferences"]["weeklyMaintenanceMinutes"] == 10080
    assert not {"minBudget", "budgetCurrency", "dailyStylingMinutes"} & cleared["preferences"].keys()
    assert cleared["preferences"]["appearanceGoals"] == "Workwear"
    assert owners[owner].style_profile["facial_profile"]
    identity.user = other
    other_prefs = client.get(route).json()["preferences"]
    assert other_prefs["maxBudget"] == 0
    assert "budgetCurrency" not in other_prefs


@pytest.mark.parametrize("field,value", [
    ("minBudget", True), ("minBudget", float("nan")), ("maxBudget", float("inf")),
    ("maxBudget", -1), ("minBudget", 1_000_001), ("budgetCurrency", "XXX"),
    ("dailyStylingMinutes", True), ("dailyStylingMinutes", 1.5),
    ("dailyStylingMinutes", 1441), ("weeklyMaintenanceMinutes", -1),
    ("weeklyMaintenanceMinutes", "30"), ("weeklyMaintenanceMinutes", 10081),
])
def test_strict_constraint_validation(field, value):
    with pytest.raises(ValidationError):
        PracticalConstraintsPatch(**{field: value})


def test_constraint_update_requires_version_and_single_budget_source(profile_client):
    client, *_ = profile_client
    route = "/v1/users/me"
    assert client.patch(route, json={"practicalConstraints": {"dailyStylingMinutes": 0}}).status_code == 422
    assert client.patch(route, json={
        "expectedVersion": 1, "maxBudget": 0,
        "practicalConstraints": {"maxBudget": 1},
    }).status_code == 422
    assert write(client, 1, budgetCurrency="EUR", maxBudget=None).json()["preferences"]["budgetCurrency"] == "EUR"
    assert write(client, 2, maxBudget=0.25, dailyStylingMinutes=1440).status_code == 200
    assert write(client, 3, maxBudget=None).json()["preferences"]["budgetCurrency"] == "EUR"
