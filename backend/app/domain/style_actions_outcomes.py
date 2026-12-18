"""H05.5-D Real-World Actions and Voluntary Outcome Reflection domain rules.

Invariants:
- Real-world actions are strictly customer-reported (`source = 'customer_reported'`),
  never inferred from impressions, clicks, saves, recommendations, goal creation,
  preparation completion, or routine check-ins.
- Exact action dates are never invented when only an approximate or unknown date is given.
- Outcome feedback is strictly voluntary, associated with an exact reported action,
  and separates: (1) action happened, (2) customer was satisfied, (3) professional
  effectiveness was verified.
- Positive outcomes never auto-mutate confirmed style preferences.
- Unsatisfactory outcomes never auto-create permanent dislikes or hard exclusions.
- Outcome next-actions are optional editable handoffs, never auto-created goals,
  auto-created routines, or auto-submitted AI requests.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Optional

ACTION_TYPES: frozenset[str] = frozenset(
    {
        "received_haircut",
        "wore_selected_outfit",
        "completed_occasion_prep",
        "tried_grooming_change",
        "used_new_outfit_combo",
        "other_appearance_action",
    }
)

DATE_PRECISIONS: frozenset[str] = frozenset({"exact", "approximate", "unknown"})
ACTION_LIFECYCLE_STATES: frozenset[str] = frozenset({"active", "corrected", "withdrawn"})
ACTION_SOURCE = "customer_reported"

OUTCOME_CHOICES: frozenset[str] = frozenset(
    {"satisfied", "partially_satisfied", "unsatisfied", "prefer_not_to_answer"}
)
OUTCOME_LIFECYCLE_STATES: frozenset[str] = frozenset({"active", "corrected", "withdrawn"})
OUTCOME_PURPOSE = "personal_progress_reflection"
OUTCOME_PROVENANCE = "customer_reported"


@dataclass(frozen=True)
class OutcomeNextAction:
    kind: str  # offer_maintenance | offer_stylist_adjustment | offer_exploration | none
    title: str
    description: str
    destination: Optional[str] = None
    editable_draft: Optional[str] = None


def validate_action_date_fields(
    *,
    date_precision: str,
    occurred_on: Optional[date],
    approximate_period: Optional[str],
    today_utc: date,
) -> tuple[Optional[date], Optional[str]]:
    """Enforce honest date precision without inventing exact dates."""
    if date_precision not in DATE_PRECISIONS:
        raise ValueError("unsupported date_precision")
    if date_precision == "exact":
        if occurred_on is None:
            raise ValueError("occurred_on is required when date_precision is exact")
        if occurred_on > today_utc:
            raise ValueError("occurred_on cannot be in the future")
        return occurred_on, None
    if occurred_on is not None:
        raise ValueError("occurred_on must be omitted when date_precision is not exact")
    cleaned_period = approximate_period.strip() if approximate_period and approximate_period.strip() else None
    if cleaned_period is not None and len(cleaned_period) > 100:
        raise ValueError("approximate_period max length is 100")
    return None, cleaned_period


def derive_outcome_next_action(
    *,
    outcome: Optional[str],
    action_title: str,
    action_type: str,
) -> OutcomeNextAction:
    """Derive optional, non-prescriptive next action from voluntary outcome."""
    if outcome is None or outcome == "prefer_not_to_answer":
        return OutcomeNextAction(
            kind="none",
            title="Outcome not recorded",
            description="You can add or update outcome feedback anytime you want.",
            destination=None,
            editable_draft=None,
        )
    if outcome == "satisfied":
        return OutcomeNextAction(
            kind="offer_maintenance",
            title="Plan optional maintenance",
            description="If you want to keep this look or habit going, you can set a voluntary schedule in Habits.",
            destination="habits",
            editable_draft=None,
        )
    if outcome == "partially_satisfied":
        return OutcomeNextAction(
            kind="offer_stylist_adjustment",
            title="Adjust with AI Stylist",
            description="Explore small adjustments in AI Stylist with an editable draft.",
            destination="stylist",
            editable_draft=f"I tried '{action_title}' ({action_type.replace('_', ' ')}) and want to adjust a few details.",
        )
    if outcome == "unsatisfied":
        return OutcomeNextAction(
            kind="offer_exploration",
            title="Explore alternatives",
            description="Try a different direction in Discover or AI Stylist at your own pace.",
            destination="discover",
            editable_draft=f"I tried '{action_title}' and would like to explore different options.",
        )
    return OutcomeNextAction(
        kind="none",
        title="Outcome not recorded",
        description="You can add or update outcome feedback anytime you want.",
    )
