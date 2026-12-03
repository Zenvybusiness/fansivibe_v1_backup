from tests.test_current_hair_beard import profile_client  # noqa: F401


def test_combined_owner_profile_preserves_explicit_state_and_evidence(profile_client):
    client, identity, owner, other, _ = profile_client
    route = "/v1/users/me"

    def checked(response, status=200):
        assert response.status_code == status, response.text
        return response.json()

    start = checked(client.get(route))
    goal = checked(client.patch(route, json={
        "expectedVersion": start["version"],
        "structuredGoalEdit": {"action": "create", "fields": {
            "category": "hair", "desiredOutcome": "Try a new cut",
            "preserveCharacteristics": "Keep the length",
        }},
    }))
    combined = {
        "styleProfile": {
            "jawlineShape": "rounded", "cowlickPresent": False,
            "beardPresent": False, "inseamCm": 75, "skinToneEvenness": "varied",
        },
        "practicalConstraints": {"dailyStylingMinutes": 0, "appearanceBoundaries": "Keep natural color"},
        "stylePreferences": {"preferredPatterns": ["stripe"], "preferredColors": []},
    }
    saved = checked(client.patch(route, json={"expectedVersion": goal["version"], **combined}))
    assert saved["structuredGoals"] == goal["structuredGoals"]
    assert saved["preferences"]["maxBudget"] == 0
    assert saved["preferences"]["dailyStylingMinutes"] == 0
    assert saved["preferences"]["stylePreferences"]["preferredColors"] == []
    assert "dislikedColors" not in saved["preferences"]["stylePreferences"]
    assert saved["styleProfile"]["cowlickPresent"] is False
    assert saved["attributeEvidence"]["cowlickPresent"]["value"] is False
    assert saved["styleProfile"]["hairLengthCm"] is None
    assert checked(client.patch(route, json={"expectedVersion": saved["version"], **combined})) == saved

    cleared = checked(client.patch(route, json={
        "expectedVersion": saved["version"], "styleProfile": {"inseamCm": None},
    }))
    assert cleared["styleProfile"]["inseamCm"] is None
    assert "inseamCm" not in cleared["attributeEvidence"]
    assert cleared["attributeEvidence"]["jawlineShape"] == saved["attributeEvidence"]["jawlineShape"]
    checked(client.patch(route, json={"expectedVersion": saved["version"], **combined}), 409)
    identity.user = other
    foreign = checked(client.get(route))
    assert foreign["structuredGoals"] == []
    assert foreign["styleProfile"]["cowlickPresent"] is None
    assert "stylePreferences" not in foreign["preferences"]
    identity.user = owner
    assert checked(client.get(route)) == cleared
