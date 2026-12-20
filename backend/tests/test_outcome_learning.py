from copy import deepcopy
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

from app.domain.outcome_learning import authorize_outcomes, current_outcome_signals

NOW = datetime(2026, 12, 20, tzinfo=timezone.utc)


def plans(overall="positive"):
    return [{"planId": "p", "linkedLookId": "look", "executions": [
        {"executionId": "e", "outcome": {"overall": overall}}
    ]}]


def test_correction_withdrawal_removal_and_repeated_execution():
    original = authorize_outcomes([], plans(), {}, now=NOW)
    assert current_outcome_signals({"my_plans": original})[0]["rating"] == "like"
    corrected = authorize_outcomes(original, plans("negative"), {}, now=NOW + timedelta(seconds=1))
    signal = current_outcome_signals({"my_plans": corrected})
    assert len(signal) == 1 and signal[0]["rating"] == "dislike"
    repeat = deepcopy(corrected)
    repeat[0]["executions"].append({"executionId": "e2", "outcome": {"overall": "positive"}})
    repeat = authorize_outcomes(corrected, repeat, {}, now=NOW + timedelta(seconds=2))
    assert len(current_outcome_signals({"my_plans": repeat})) == 2
    corrected[0]["executions"][0]["outcome"]["withdrawnAt"] = NOW.isoformat()
    assert current_outcome_signals({"my_plans": corrected}) == []
    assert current_outcome_signals({"my_plans": []}) == []


def test_disabled_collection_and_reset_cannot_replay_authorization():
    disabled = {"behavioral_learning": {"enabled": False}}
    original = authorize_outcomes([], plans(), disabled, now=NOW)
    assert current_outcome_signals({"my_plans": original}) == []
    original = authorize_outcomes([], plans(), {}, now=NOW)
    replay = deepcopy(original)
    replay[0]["executions"][0]["outcome"]["_learning"]["receivedAt"] = (NOW + timedelta(days=1)).isoformat()
    replay = authorize_outcomes(original, replay, {}, now=NOW + timedelta(days=1))
    assert replay == original
    reset = {"enabled": True, "cutoff_at": NOW.isoformat()}
    assert current_outcome_signals({"my_plans": replay, "behavioral_learning": reset}) == []


def test_legacy_and_ambiguous_outcomes_are_not_fabricated_learning():
    assert current_outcome_signals({"my_plans": plans()}) == []
    for overall in ("mixed", "prefer_not_to_answer", None):
        stamped = authorize_outcomes([], plans(overall), {}, now=NOW)
        assert current_outcome_signals({"my_plans": stamped}) == []


def test_relinking_cannot_transfer_authorization_while_disabled():
    original = authorize_outcomes([], plans(), {}, now=NOW)
    changed = deepcopy(original)
    changed[0]["linkedLookId"] = "different"
    changed = authorize_outcomes(original, changed, {"behavioral_learning": {"enabled": False}}, now=NOW)
    assert current_outcome_signals({"my_plans": changed}) == []


def test_recommendation_feedback_reads_only_current_owned_outcome():
    from app.domain.services.analysis_rules import build_feedback_context
    owner, look = uuid4(), uuid4()
    source = plans()
    source[0]['linkedLookId'] = str(look)
    source = authorize_outcomes([], source, {}, now=NOW)
    profile = SimpleNamespace(preferences={'my_plans': source})
    item = str(uuid4())
    record = SimpleNamespace(snapshot={'items': [{'id': item}]})
    seen = []
    def get_look(**kwargs):
        seen.append(kwargs)
        return record
    kwargs = dict(user_id=owner, profiles=SimpleNamespace(get_profile=lambda **_: profile),
                  saved_looks=SimpleNamespace(get_for_user=get_look))
    from unittest.mock import patch
    with patch('app.domain.services.analysis_rules._extract_saved_look_item_ids', return_value=frozenset([item])):
        assert build_feedback_context(**kwargs).liked_outfits == (frozenset([item]),)
        assert seen == [{'user_id': owner, 'saved_look_id': look}]
        source[0]['executions'][0]['outcome']['withdrawnAt'] = NOW.isoformat()
        assert not build_feedback_context(**kwargs).liked_outfits
