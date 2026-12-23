from app.application.scan_stylist import scan_stylist_view


def test_profile_style_is_reused_without_confirming_visual_observations():
    view = scan_stylist_view(
        {"garment": {"style": "Street"}},
        {},
        {"explicit_style_preferences": {"preferredAesthetics": ["minimalist"]}},
    )
    assert view["effectiveAnswers"] == {"style": "Minimal"}
    assert view["answerSources"] == {"style": "profile"}
    assert view["nextQuestion"] == "comfort"
    assert view["answers"] == {}


def test_skips_and_corrections_override_profile_without_reasking():
    view = scan_stylist_view({}, {"comfort": "Skipped", "occasion": "Work", "style": "Classic"},
        {"explicit_style_preferences": {"preferredAesthetics": ["minimalist"]}})
    assert view["nextQuestion"] is None
    assert view["effectiveAnswers"]["style"] == "Classic"
    assert view["answerSources"]["style"] == "answer"
    assert len(view["suggestions"]) == 2


def test_multiple_profile_styles_do_not_assume_current_intent():
    view = scan_stylist_view({}, {},
        {"explicit_style_preferences": {"preferredAesthetics": ["classic", "minimalist"]}})
    assert "style" not in view["effectiveAnswers"]
