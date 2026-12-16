"""H05.5-D Style Challenges domain rules and bounded challenge catalog.

Invariants:
- Suggestions are optional and dismissible; a suggestion is NOT an accepted challenge.
- Opening a feature or viewing content NEVER completes a challenge.
- Completing preparation tasks does not automatically prove a real-world action.
- Required resources (e.g. owned wardrobe items, active routines) are verified through
  existing authoritative repositories; unavailable resources yield an honest
  alternative or withhold the challenge rather than silently substituting.
- No draft FFO knowledge or fabricated professional claims.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Optional

CHALLENGE_STATUSES: frozenset[str] = frozenset(
    {"suggested", "active", "paused", "completed", "withdrawn"}
)

ALLOWED_CHALLENGE_TRANSITIONS: dict[str, frozenset[str]] = {
    "suggested": frozenset({"active", "withdrawn"}),
    "active": frozenset({"active", "paused", "completed", "withdrawn"}),
    "paused": frozenset({"paused", "active", "withdrawn"}),
    "completed": frozenset({"completed"}),
    "withdrawn": frozenset({"withdrawn"}),
}

MAX_ACTIVE_CHALLENGES_PER_USER = 10


@dataclass(frozen=True)
class ChallengeActivityDef:
    step_id: str
    label: str
    requires_confirmation: bool = True


@dataclass(frozen=True)
class ChallengeDefinition:
    challenge_key: str
    revision: int
    title: str
    description: str
    purpose: str
    domain: str
    required_resources: tuple[str, ...]  # e.g. ("wardrobe_item",), ("active_routine",), ()
    activities: tuple[ChallengeActivityDef, ...]
    completion_criteria: tuple[str, ...]
    evidence_authority: str
    destination: str  # discover | stylist | hairstyle | wardrobe | habits
    action_label: str
    alternative_hint: Optional[str] = None


CHALLENGE_CATALOG: tuple[ChallengeDefinition, ...] = (
    ChallengeDefinition(
        challenge_key="multi_outfit_existing_garment",
        revision=1,
        title="Create multiple outfits using an existing garment",
        description="Build two distinct outfit combinations around one piece you already own.",
        purpose="Get more value from your current wardrobe without unnecessary purchases.",
        domain="wardrobe",
        required_resources=("wardrobe_item",),
        activities=(
            ChallengeActivityDef("select_garment", "Choose an owned wardrobe item to build around"),
            ChallengeActivityDef("build_two_looks", "Combine it into two distinct outfits in AI Stylist or Wardrobe"),
            ChallengeActivityDef("confirm_looks", "Confirm both combinations feel practical for your week"),
        ),
        completion_criteria=(
            "Select an owned garment",
            "Create at least two distinct outfit combinations",
            "Confirm completion",
        ),
        evidence_authority="wardrobe_ownership_and_customer_confirmation",
        destination="stylist",
        action_label="Build in AI Stylist",
        alternative_hint="Add at least one item to your Wardrobe first, or explore style references in Discover.",
    ),
    ChallengeDefinition(
        challenge_key="compare_appearance_references",
        revision=1,
        title="Compare appearance references",
        description="Review and compare 2–3 style or haircut references side by side before deciding.",
        purpose="Clarify what fits your preferences and everyday maintenance before making a change.",
        domain="personal_style",
        required_resources=(),
        activities=(
            ChallengeActivityDef("browse_references", "Explore style references in Discover"),
            ChallengeActivityDef("compare_shortlist", "Compare at least two saved or shortlisted references"),
        ),
        completion_criteria=(
            "Compare at least two appearance references",
            "Confirm your takeaway",
        ),
        evidence_authority="customer_confirmed_activity",
        destination="discover",
        action_label="Explore in Discover",
    ),
    ChallengeDefinition(
        challenge_key="create_hairstyle_shortlist",
        revision=1,
        title="Create a hairstyle shortlist",
        description="Shortlist 2–3 practical hairstyle references to discuss at your next cut.",
        purpose="Walk into an appointment with clear visual references rather than guessing.",
        domain="hair",
        required_resources=(),
        activities=(
            ChallengeActivityDef("review_hair_options", "Review hairstyle options"),
            ChallengeActivityDef("save_shortlist", "Save or note 2–3 candidates you would consider"),
        ),
        completion_criteria=(
            "Review hairstyle references",
            "Confirm your shortlist is ready",
        ),
        evidence_authority="customer_confirmed_activity",
        destination="hairstyle",
        action_label="Open Find Hairstyle",
    ),
    ChallengeDefinition(
        challenge_key="organize_selected_wardrobe",
        revision=1,
        title="Organize selected wardrobe items",
        description="Review a focused set of wardrobe items to check fit, condition, and readiness.",
        purpose="Keep your wardrobe accurate so outfit planning reflects what you actually wear.",
        domain="wardrobe",
        required_resources=("wardrobe_item",),
        activities=(
            ChallengeActivityDef("review_items", "Review selected items in your Wardrobe"),
            ChallengeActivityDef("confirm_status", "Confirm which items are ready to wear"),
        ),
        completion_criteria=(
            "Review owned wardrobe items",
            "Confirm organization is complete",
        ),
        evidence_authority="wardrobe_ownership_and_customer_confirmation",
        destination="wardrobe",
        action_label="Open Wardrobe",
        alternative_hint="Add items to your Wardrobe to unlock wardrobe organization challenges.",
    ),
    ChallengeDefinition(
        challenge_key="prepare_occasion_outfit",
        revision=1,
        title="Prepare an outfit for an occasion",
        description="Plan and check your outfit ahead of an upcoming occasion.",
        purpose="Avoid last-minute outfit stress by confirming pieces and fit in advance.",
        domain="occasion",
        required_resources=(),
        activities=(
            ChallengeActivityDef("confirm_occasion", "Confirm the occasion setting and dress expectations"),
            ChallengeActivityDef("plan_outfit", "Plan or review the outfit pieces in AI Stylist"),
        ),
        completion_criteria=(
            "Confirm occasion requirements",
            "Confirm your outfit plan is ready",
        ),
        evidence_authority="customer_confirmed_activity",
        destination="stylist",
        action_label="Plan in AI Stylist",
    ),
    ChallengeDefinition(
        challenge_key="follow_customer_routine",
        revision=1,
        title="Follow a customer-selected routine",
        description="Check in on your chosen routine across three scheduled days.",
        purpose="Build steady consistency on a habit you chose for yourself.",
        domain="general",
        required_resources=("active_routine",),
        activities=(
            ChallengeActivityDef("select_routine", "Confirm the active routine you want to focus on"),
            ChallengeActivityDef("complete_checkins", "Complete three scheduled routine check-ins"),
        ),
        completion_criteria=(
            "Have an active customer-selected routine",
            "Complete scheduled check-ins and confirm",
        ),
        evidence_authority="routine_checkin_and_customer_confirmation",
        destination="habits",
        action_label="Open Habits",
        alternative_hint="Create a voluntary routine in Habits first to track a routine challenge.",
    ),
    ChallengeDefinition(
        challenge_key="explore_color_coordination",
        revision=1,
        title="Explore a style or colour-coordination concept",
        description="Explore one colour pairing or coordination idea using approved style guides.",
        purpose="Expand outfit versatility using combinations you already feel comfortable wearing.",
        domain="personal_style",
        required_resources=(),
        activities=(
            ChallengeActivityDef("read_concept", "Explore colour or style coordination references in Discover"),
            ChallengeActivityDef("note_application", "Confirm one pairing idea you want to try"),
        ),
        completion_criteria=(
            "Explore a coordination concept",
            "Confirm your takeaway",
        ),
        evidence_authority="approved_educational_guide_and_customer_confirmation",
        destination="discover",
        action_label="Explore in Discover",
    ),
)

CHALLENGE_CATALOG_BY_KEY: dict[str, ChallengeDefinition] = {
    item.challenge_key: item for item in CHALLENGE_CATALOG
}


@dataclass(frozen=True)
class ChallengeEligibility:
    definition: ChallengeDefinition
    eligible: bool
    ineligible_reason: Optional[str] = None
    priority_score: int = 0


def evaluate_challenge_catalog(
    *,
    wardrobe_count: int,
    active_routine_count: int,
    active_goal_categories: Iterable[str],
    existing_challenge_keys: Mapping[str, str],  # key -> latest status
    excluded_domains: Iterable[str] = (),
) -> list[ChallengeEligibility]:
    """Deterministically rank and filter challenge definitions for a customer."""
    goal_cats = {c for c in active_goal_categories if c}
    excluded = {d for d in excluded_domains if d}
    results: list[ChallengeEligibility] = []

    for definition in CHALLENGE_CATALOG:
        if definition.domain in excluded:
            results.append(
                ChallengeEligibility(
                    definition=definition,
                    eligible=False,
                    ineligible_reason="excluded_by_customer_constraint",
                )
            )
            continue

        existing_status = existing_challenge_keys.get(definition.challenge_key)
        if existing_status in ("active", "paused"):
            results.append(
                ChallengeEligibility(
                    definition=definition,
                    eligible=False,
                    ineligible_reason="already_active_or_paused",
                )
            )
            continue
        if existing_status == "withdrawn":
            results.append(
                ChallengeEligibility(
                    definition=definition,
                    eligible=False,
                    ineligible_reason="dismissed_or_withdrawn",
                )
            )
            continue

        missing_resource: Optional[str] = None
        if "wardrobe_item" in definition.required_resources and wardrobe_count <= 0:
            missing_resource = "missing_wardrobe_item"
        elif "active_routine" in definition.required_resources and active_routine_count <= 0:
            missing_resource = "missing_active_routine"

        if missing_resource is not None:
            results.append(
                ChallengeEligibility(
                    definition=definition,
                    eligible=False,
                    ineligible_reason=missing_resource,
                )
            )
            continue

        score = 10
        if definition.domain in goal_cats:
            score += 20
        if existing_status == "completed":
            score -= 15  # Avoid excessive repetition of already-completed challenges.

        results.append(
            ChallengeEligibility(
                definition=definition,
                eligible=True,
                priority_score=score,
            )
        )

    results.sort(key=lambda item: (not item.eligible, -item.priority_score, item.definition.challenge_key))
    return results


def build_initial_activities_state(definition: ChallengeDefinition) -> list[dict[str, Any]]:
    return [
        {
            "stepId": act.step_id,
            "label": act.label,
            "requiresConfirmation": act.requires_confirmation,
            "completed": False,
            "completedAt": None,
            "evidenceConfirmed": False,
        }
        for act in definition.activities
    ]


def compute_challenge_progress(activities_state: Iterable[Mapping[str, Any]]) -> tuple[int, int]:
    total = 0
    done = 0
    for item in activities_state:
        total += 1
        if bool(item.get("completed")):
            done += 1
    return done, total
