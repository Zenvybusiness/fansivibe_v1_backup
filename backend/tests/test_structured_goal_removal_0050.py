"""Current-head (0050) PostgreSQL integration tests for structured goal removal.

Complements historical revision 0041 verification (which predates migrations
0043-0045: style_preparation_tasks, style_routines, style_challenges,
style_real_world_actions).
"""

from __future__ import annotations

import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.infrastructure.db import models
from app.infrastructure.db.session import SessionLocal, engine
from app.main import app


pytestmark = pytest.mark.skipif(
    not os.environ.get("FANSIVIBE_TEST_DATABASE_URL"),
    reason="Requires isolated disposable PostgreSQL 16 test database at revision 0050.",
)

PROFILE = "/v1/users/me"


def _register(client: TestClient) -> tuple[str, dict[str, str]]:
    email = f"goal0050-{uuid4().hex[:10]}@example.com"
    resp = client.post(
        "/v1/auth/register",
        headers={"Idempotency-Key": uuid4().hex},
        json={
            "email": email,
            "password": "StrongPassword!123",
            "displayName": "Goal Owner",
        },
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    with SessionLocal() as db:
        owner_id = str(
            db.query(models.Users.id)
            .filter(models.Users.auth_subject == email)
            .scalar()
        )
    return owner_id, {"Authorization": f"Bearer {body['accessToken']}"}


def _patch(client: TestClient, headers: dict[str, str], version: int, **body):
    return client.patch(
        PROFILE,
        headers=headers,
        json={"expectedVersion": version, **body},
    )


def test_structured_goal_removal_0050_conflict_persistence_and_isolation():
    with TestClient(app) as client:
        # Unauthenticated requests fail closed.
        assert (
            client.patch(
                PROFILE,
                json={
                    "expectedVersion": 0,
                    "structuredGoalEdit": {"action": "remove", "goalId": str(uuid4())},
                },
            ).status_code
            == 401
        )

        owner_a_id, headers_a = _register(client)
        _, headers_b = _register(client)

        initial = client.get(PROFILE, headers=headers_a)
        assert initial.status_code == 200, initial.text
        version = initial.json()["version"]

        # Set an unrelated preference first (goal edits must be submitted separately).
        note_resp = _patch(client, headers_a, version, appearanceGoals="Keep this note")
        assert note_resp.status_code == 200, note_resp.text
        version = note_resp.json()["version"]

        with_note = _patch(
            client,
            headers_a,
            version,
            structuredGoalEdit={
                "action": "create",
                "fields": {"category": "hair", "desiredOutcome": "Clean taper", "priority": "high"},
            },
        )
        assert with_note.status_code == 200, with_note.text
        g1 = with_note.json()["structuredGoals"][0]["goalId"]
        version = with_note.json()["version"]

        with_two = _patch(
            client,
            headers_a,
            version,
            structuredGoalEdit={
                "action": "create",
                "fields": {"category": "wardrobe", "desiredOutcome": "Capsule shirts", "priority": "medium"},
            },
        )
        assert with_two.status_code == 200, with_two.text
        g2 = with_two.json()["structuredGoals"][1]["goalId"]
        version = with_two.json()["version"]

        # Owner B cannot remove Owner A's goal.
        prof_b = client.get(PROFILE, headers=headers_b).json()
        cross = _patch(
            client,
            headers_b,
            prof_b["version"],
            structuredGoalEdit={"action": "remove", "goalId": g1},
        )
        assert cross.status_code == 404, cross.text

        # Insert a linked preparation task (migration 0043 table) for g1.
        with SessionLocal() as db:
            db.add(
                models.StylePreparationTask(
                    user_id=owner_a_id,
                    goal_id=g1,
                    title="Book trim",
                    lifecycle_state="active",
                    source="user",
                )
            )
            db.commit()

        # Removing g1 fails with 409 conflict (prevents unintended data loss).
        blocked = _patch(
            client,
            headers_a,
            version,
            structuredGoalEdit={"action": "remove", "goalId": g1},
        )
        assert blocked.status_code == 409, blocked.text

        # Removing unlinked g2 succeeds and preserves g1 + unrelated preference.
        removed = _patch(
            client,
            headers_a,
            version,
            structuredGoalEdit={"action": "remove", "goalId": g2},
        )
        assert removed.status_code == 200, removed.text
        assert [g["goalId"] for g in removed.json()["structuredGoals"]] == [g1]
        assert removed.json()["preferences"]["appearanceGoals"] == "Keep this note"

    # Fresh client / disposed connection pool simulates backend restart.
    engine.dispose()
    with TestClient(app) as restarted:
        after = restarted.get(PROFILE, headers=headers_a)
        assert after.status_code == 200, after.text
        assert [g["goalId"] for g in after.json()["structuredGoals"]] == [g1]
        assert after.json()["preferences"]["appearanceGoals"] == "Keep this note"

        # Cleanup task and verify g1 stays intact until task is removed.
        with SessionLocal() as db:
            db.query(models.StylePreparationTask).filter(
                models.StylePreparationTask.user_id == owner_a_id
            ).delete()
            db.commit()
