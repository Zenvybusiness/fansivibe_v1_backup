"""Reconcile learning from current plan outcomes; never append stale copies.

Authorization and receipt times are server-owned JSONB metadata. Corrections
replace contributions and withdrawal/removal eliminates them at the next read.
"""

from copy import deepcopy
from datetime import datetime, timezone

from app.domain.learning_controls import LearningControls


def authorize_outcomes(previous: list, current: list, preferences: dict, *, now=None) -> list:
    now = now or datetime.now(timezone.utc)
    allowed = LearningControls.from_preferences(preferences).enabled
    prior = {
        (plan.get("planId"), execution.get("executionId")): (plan.get("linkedLookId"), execution.get("outcome"))
        for plan in previous for execution in plan.get("executions", [])
    }
    result = deepcopy(current)
    for plan in result:
        for execution in plan.get("executions", []):
            outcome = execution.get("outcome")
            if not isinstance(outcome, dict):
                continue
            key = (plan.get("planId"), execution.get("executionId"))
            old_look, old = prior.get(key, (None, None))
            outcome.pop("_learning", None)
            old_values = {k: v for k, v in (old or {}).items() if k != "_learning"}
            if outcome == old_values and old_look == plan.get("linkedLookId"):
                if isinstance(old, dict) and "_learning" in old:
                    outcome["_learning"] = deepcopy(old["_learning"])
            else:
                outcome["_learning"] = {"authorized": allowed, "receivedAt": now.isoformat()}
    return result


def current_outcome_signals(preferences: dict) -> list[dict]:
    controls = LearningControls.from_preferences(preferences)
    if not controls.enabled:
        return []
    signals = []
    for plan in preferences.get("my_plans", []) or []:
        if not isinstance(plan, dict) or plan.get("status") == "cancelled":
            continue
        for execution in plan.get("executions", []) or []:
            outcome = execution.get("outcome") or {}
            evidence = outcome.get("_learning") or {}
            if evidence.get("authorized") is not True or outcome.get("withdrawnAt"):
                continue
            try:
                stamp = datetime.fromisoformat(evidence["receivedAt"])
                if stamp.utcoffset() is None or not controls.allows(stamp):
                    continue
            except (KeyError, TypeError, ValueError):
                continue
            # Do not infer valence from ambiguous/missing individual dimensions.
            overall = outcome.get("overall")
            if overall not in ("positive", "negative") or not plan.get("linkedLookId"):
                continue
            signals.append({
                "evidenceId": f"plan:{plan['planId']}:execution:{execution['executionId']}",
                "lookId": plan["linkedLookId"],
                "rating": "like" if overall == "positive" else "dislike",
                "occurredAt": stamp,
            })
    return sorted(signals, key=lambda signal: (signal["occurredAt"], signal["evidenceId"]))
