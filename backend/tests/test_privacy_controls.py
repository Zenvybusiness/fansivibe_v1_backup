from dataclasses import replace
from uuid import uuid4
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.api.errors import ApiError
from app.application.privacy_controls import update_privacy_controls
from app.domain.learning_controls import LearningControls
from app.domain.privacy_controls import PrivacyControls, recommendation_profile
from app.domain.services.context_builder import ContextBuilder
from app.domain.services.decision_context import OwnerScope, RequestContext
from tests.test_learning_controls import State


def test_versioned_permissions_preserve_behavioral_choice_and_other_data():
    state = State(uuid4())
    state.profile.preferences['behavioral_learning'] = {'enabled': True}
    old = dict(state.profile.preferences)
    result = update_privacy_controls(state, owner=state.profile.user_id,
        expected_version=state.profile.version, persistent=False, cross_tab=True)
    assert {k: result.preferences[k] for k in old} == old
    assert not LearningControls.from_preferences(result.preferences).enabled
    assert LearningControls.from_preferences(result.preferences, respect_privacy=False).enabled
    assert not PrivacyControls.from_preferences(result.preferences).allows_shared_context
    writes = state.writes
    update_privacy_controls(state, owner=result.user_id, expected_version=result.version,
                            persistent=False, cross_tab=True)
    assert state.writes == writes
    with pytest.raises(ApiError) as error:
        update_privacy_controls(state, owner=result.user_id, expected_version=result.version - 1,
                                persistent=True, cross_tab=True)
    assert error.value.status_code == 409


@pytest.mark.parametrize('key', ['persistentPersonalization', 'crossTabPersonalization'])
def test_context_excludes_saved_appearance_but_keeps_current_task(key):
    permissions = {'persistentPersonalization': True, 'crossTabPersonalization': True, key: False}
    result = ContextBuilder.build(owner=OwnerScope.authenticated('owner'),
        style_profile={'face_shape': 'oval'}, preferences={'privacy_controls': permissions},
        observations={'faceShape': {'value': 'round', 'status': 'estimated', 'source': 'test'}},
        saved_look_ids=['old'])
    assert result.context.appearance.face.face_shape == 'round'
    assert not result.context.history_learning.saved_look_ids
    assert not result.context.history_learning.learning_controls.enabled


def test_recommendation_projection_leaves_account_record_intact():
    state = State(uuid4())
    profile = replace(state.profile, style_profile={'face_shape': 'oval'}, preferences={
        'privacy_controls': {'persistentPersonalization': False, 'crossTabPersonalization': True},
        'preferred_occasions': ['work'],
    })
    projected = recommendation_profile(profile)
    assert projected.style_profile == {}
    assert 'preferred_occasions' not in projected.preferences
    assert profile.style_profile == {'face_shape': 'oval'}


@pytest.mark.parametrize('persistent,cross,expected_reads', [(True, True, 1), (False, True, 0), (True, False, 0)])
def test_discover_consumer_only_reads_wardrobe_with_permission(persistent, cross, expected_reads):
    from app.application.for_you import PersonalizeForYou
    state = State(uuid4())
    profile = replace(state.profile, preferences={
        'privacy_controls': {'persistentPersonalization': persistent, 'crossTabPersonalization': cross},
    })
    wardrobe = Mock()
    wardrobe.get_for_user.return_value = ([], 0)
    service = PersonalizeForYou(Mock(), SimpleNamespace(get_profile=lambda **_: profile), wardrobe)
    service._resolve_context(profile.user_id, False, None)
    assert wardrobe.get_for_user.call_count == expected_reads


@pytest.mark.parametrize('enabled', [True, False])
def test_signal_repository_respects_learning_permission(enabled):
    from app.infrastructure.db.repositories import LearningSignalRepositorySQL
    session = Mock()
    session.scalar.return_value = {'behavioral_learning': {'enabled': enabled}}
    LearningSignalRepositorySQL(session).insert_look_saved(user_id=uuid4(), label='test', context=None)
    assert session.add.call_count == int(enabled)


@pytest.mark.parametrize('enabled', [True, False])
def test_home_chat_reuse_obeys_privacy(monkeypatch, enabled):
    import asyncio
    import app.main as main

    state = State(uuid4())
    profile = replace(state.profile, preferences={
        'privacy_controls': {'persistentPersonalization': enabled, 'crossTabPersonalization': True},
    })
    monkeypatch.setattr(main, 'get_current_user_id', lambda *_: profile.user_id)
    monkeypatch.setattr(main, 'UserStateRepositorySQL', lambda _: SimpleNamespace(get_profile=lambda **_: profile))
    wardrobe = Mock(return_value=[])
    looks = Mock(return_value=([], []))
    monkeypatch.setattr(main, '_load_authoritative_wardrobe', wardrobe)
    monkeypatch.setattr(main, '_load_authoritative_saved_looks', looks)
    monkeypatch.setattr(main.engine, 'handle', Mock(return_value=None))
    request = main.AssistantRequest(homeTask='ask', messages=[{'role': 'user', 'content': 'Hello'}])
    asyncio.run(main.assistant_chat(request, db=Mock(), authorization='test', weather_provider=None))
    assert wardrobe.call_count == int(enabled)
    assert looks.call_count == int(enabled)


@pytest.mark.parametrize('enabled', [True, False])
def test_today_event_reuse_obeys_privacy(monkeypatch, enabled):
    import asyncio
    from app.application import today

    state = State(uuid4())
    profile = replace(state.profile, preferences={
        'privacy_controls': {'persistentPersonalization': True, 'crossTabPersonalization': enabled},
    })
    item = SimpleNamespace(id=uuid4())
    monkeypatch.setattr(today, '_load_owner_wardrobe', lambda **_: [item])
    events = Mock()
    events.list_for_user.return_value = ([], 0)
    class ReachedStyle(Exception):
        pass
    def stop_at_style(**_):
        raise ReachedStyle
    monkeypatch.setattr(today, '_style_dna', stop_at_style)
    with pytest.raises(ReachedStyle):
        asyncio.run(today._derive_today_look(events=events, event_types=Mock(),
            wardrobe_items=Mock(), user_state=SimpleNamespace(get_profile=lambda **_: profile),
            user_id=profile.user_id, key=None))
    assert events.list_for_user.call_count == int(enabled)


@pytest.mark.parametrize('enabled', [True, False])
def test_wardrobe_insight_saved_look_reuse_obeys_privacy(enabled):
    from app.application.wardrobe import GetWardrobeInsight

    state = State(uuid4())
    profile = replace(state.profile, preferences={
        'privacy_controls': {'persistentPersonalization': enabled, 'crossTabPersonalization': True},
    })
    wardrobe, looks = Mock(), Mock()
    wardrobe.get_insight_summary.return_value = SimpleNamespace(
        total=1, counts_by_category={'tops': 1}, favorite_count=0)
    looks.get_outfit_coverage.return_value = SimpleNamespace(represented_categories=['tops'])
    result = GetWardrobeInsight(wardrobe=wardrobe, saved_looks=looks,
        user_state=SimpleNamespace(get_profile=lambda **_: profile))(user_id=profile.user_id)
    assert result is not None
    assert looks.get_outfit_coverage.call_count == int(enabled)
