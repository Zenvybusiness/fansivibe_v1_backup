"""AS04-A/B — Adaptive Interview Appearance Preparation Decision Support.

Implements a bounded, task-specific missing-information and evidence-grounded
recommendation policy for the first complete AI Stylist journey:
Interview Appearance Preparation, built on reusable `adaptive_support`
mechanisms.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import List, Optional, Sequence
from uuid import UUID

from app.ai import adaptive_support, intent, tools
from app.domain.value_objects import WeatherContext
from app.infrastructure.external.ephemeral_repositories import (
    EphemeralWardrobeItemRepository,
)
from app.models.schemas import (
    AssistantReply,
    ChatMessage,
    ClarificationOption,
    SuggestionCard,
    UserContext,
)

_INTERVIEW_TRIGGER_RE = re.compile(
    r"\b(job\s+interview|panel\s+interview|tech\s+interview|corporate\s+interview|interview)\b",
    re.IGNORECASE,
)

_UNRELATED_OCCASION_RE = re.compile(
    r"\b(wedding|gala|black\s+tie|date|anniversary|party|club|vacation|flight|airport)\b",
    re.IGNORECASE,
)

_SKIP_RE = re.compile(
    r"\b(skip|not\s+sure|just\s+recommend|proceed|either|anything|whatever\s+works)\b",
    re.IGNORECASE,
)

_CORPORATE_RE = re.compile(
    r"\b(corporate|finance|banking|law|legal|executive|consulting|suit|very\s+formal|corporate\s+formal|make\s+it\s+more\s+formal|more\s+formal)\b",
    re.IGNORECASE,
)

_BUSINESS_CASUAL_RE = re.compile(
    r"\b(business\s+casual|smart\s+office|standard\s+office)\b",
    re.IGNORECASE,
)

_SMART_CASUAL_RE = re.compile(
    r"\b(smart\s+casual|startup|tech|creative|more\s+casual|relaxed)\b",
    re.IGNORECASE,
)

_VIDEO_RE = re.compile(
    r"\b(video|remote|zoom|teams|virtual|online|webcam)\b",
    re.IGNORECASE,
)

_IN_PERSON_RE = re.compile(
    r"\b(in[- ]person|on[- ]site|onsite)\b",
    re.IGNORECASE,
)

_NO_BLAZER_RE = re.compile(
    r"\b(no\s+blazer|without\s+(?:a\s+)?blazer|no\s+suit|no\s+jacket|no\s+tie)\b",
    re.IGNORECASE,
)

_GROOMING_FOCUS_RE = re.compile(
    r"\b(grooming|hair|hairstyle|beard|shave|appearance|checklist)\b",
    re.IGNORECASE,
)

_DRESS_CODE_QUESTION_MARKER = "What dress code fits the interview"


@dataclass(frozen=True)
class InterviewContext:
    """Task-local + authorized known state for interview preparation."""

    dress_code: Optional[str] = None  # corporate_formal | business_casual | smart_casual
    setting: Optional[str] = None  # video | in_person
    focus_grooming: bool = False
    no_blazer: bool = False
    skipped_missing_info: bool = False
    dress_code_already_asked: bool = False
    task_local_exclusions: tuple[str, ...] = ()
    task_local_budget: Optional[adaptive_support.BudgetConstraint] = None
    slot_to_swap: Optional[str] = None
    include_alternatives: bool = False

    @property
    def is_provisional(self) -> bool:
        """True whenever employer dress code was skipped or never confirmed."""
        return self.dress_code is None


def is_interview_journey(
    messages: Sequence[ChatMessage],
    classified_intent: str,
) -> bool:
    """Return True when the active turn belongs to Interview Preparation."""
    if not messages:
        return False
    if classified_intent in (
        intent.INTENT_NAVIGATE,
        intent.INTENT_GREETING,
        intent.INTENT_THANKS,
    ):
        return False

    last_user = ""
    for m in reversed(messages):
        if m.role == "user":
            last_user = m.content
            break
    if not last_user:
        return False

    if _INTERVIEW_TRIGGER_RE.search(last_user):
        return True

    if _UNRELATED_OCCASION_RE.search(last_user):
        return False

    for m in messages[:-1]:
        if m.role == "user" and _INTERVIEW_TRIGGER_RE.search(m.content):
            return True
    return False


def extract_interview_context(
    messages: Sequence[ChatMessage],
    *,
    slot_to_swap: Optional[str] = None,
    include_alternatives: bool = False,
) -> InterviewContext:
    """Parse task-local interview constraints across conversation turns."""
    dress_code: Optional[str] = None
    setting: Optional[str] = None
    focus_grooming = False
    no_blazer = False
    skipped = False
    dress_code_asked = False
    exclusions: list[str] = []
    budget: Optional[adaptive_support.BudgetConstraint] = None

    for msg in messages:
        text = msg.content or ""
        if msg.role == "assistant":
            if _DRESS_CODE_QUESTION_MARKER in text:
                dress_code_asked = True
            continue

        # Latest explicit dress code overrides prior dress code or skip.
        if _CORPORATE_RE.search(text):
            dress_code = "corporate_formal"
            skipped = False
        elif _BUSINESS_CASUAL_RE.search(text):
            dress_code = "business_casual"
            skipped = False
        elif _SMART_CASUAL_RE.search(text):
            dress_code = "smart_casual"
            skipped = False

        if _VIDEO_RE.search(text):
            setting = "video"
        elif _IN_PERSON_RE.search(text):
            setting = "in_person"

        if _GROOMING_FOCUS_RE.search(text):
            focus_grooming = True
        if _NO_BLAZER_RE.search(text):
            no_blazer = True
        if _SKIP_RE.search(text) and dress_code is None:
            skipped = True

        for mat in adaptive_support.parse_task_local_material_exclusions(text):
            if mat not in exclusions:
                exclusions.append(mat)

        parsed_budget = adaptive_support.parse_task_local_budget(text)
        if parsed_budget is not None:
            budget = parsed_budget

    return InterviewContext(
        dress_code=dress_code,
        setting=setting,
        focus_grooming=focus_grooming,
        no_blazer=no_blazer,
        skipped_missing_info=skipped,
        dress_code_already_asked=dress_code_asked,
        task_local_exclusions=tuple(exclusions),
        task_local_budget=budget,
        slot_to_swap=slot_to_swap,
        include_alternatives=include_alternatives,
    )


def _dress_code_label(dress_code: Optional[str]) -> str:
    return {
        "corporate_formal": "corporate formal",
        "business_casual": "business casual",
        "smart_casual": "smart casual",
    }.get(dress_code or "", "provisional business-casual")


def _general_interview_guidance(
    dress_code: Optional[str],
    *,
    no_blazer: bool,
    provisional: bool,
    constraint_notes: list[str],
) -> tuple[str, list[str]]:
    """Honest general guidance when wardrobe lacks a complete owned outfit."""
    dc = dress_code or "business_casual"
    if dc == "corporate_formal":
        title = "Corporate Formal Interview Guide"
        items = [
            "Top: Crisp white or light-blue collared button-down shirt",
            "Bottom: Tailored charcoal or navy dress trousers",
            "Layer: Structured navy or charcoal blazer"
            if not no_blazer
            else "Layer: Skipped blazer per your request (note: corporate formal typically expects a blazer — keep shirt crisp and tucked)",
            "Footwear: Clean dark leather oxfords or derbies",
        ]
    elif dc == "smart_casual":
        title = "Smart-Casual Interview Guide"
        items = [
            "Top: Clean collared oxford, polo, or fine-knit crewneck",
            "Bottom: Tailored chinos or dark, clean-cut trousers",
            "Layer: Unstructured overshirt or light jacket"
            if not no_blazer
            else "Layer: Optional (clean, well-fitted top alone works well)",
            "Footwear: Clean minimalist leather sneakers or loafers",
        ]
    else:
        title = (
            "Provisional Interview Guide (Business-Casual Default)"
            if provisional
            else "Business-Casual Interview Guide"
        )
        items = [
            "Top: Pressed button-down shirt in white, light blue, or muted neutral",
            "Bottom: Tailored navy, charcoal, or khaki chinos/trousers",
            "Layer: Optional structured blazer for extra polish"
            if not no_blazer
            else "Layer: Skipped blazer — ensure crisp collar and clean belt",
            "Footwear: Clean leather loafers or derbies",
        ]
    if constraint_notes:
        items.append("Respecting your constraints: " + "; ".join(constraint_notes))
    return title, items


def _preparation_checklist(
    ctx: InterviewContext,
    weather_context: Optional[WeatherContext | str],
) -> SuggestionCard:
    items = [
        "Garments: Steam or press shirt/trousers and check for lint or loose threads",
        "Footwear & belt: Wipe down shoes and match belt/shoe tone",
        "Grooming: Tidy neckline/hair edges, clean nails, avoid heavy fragrance",
    ]
    if ctx.setting == "video":
        items.append(
            "Video setup: Check collar framing on camera, neutral lighting, and solid/muted top"
        )
    else:
        items.append(
            "Arrival: Plan outerwear for transit and arrive 10 minutes early to compose"
        )
    if isinstance(weather_context, WeatherContext):
        items.append(
            f"Weather check: {int(round(weather_context.temperature_c))}°C ({weather_context.condition_text})"
        )
    return SuggestionCard(
        kind="tip",
        title="Interview Preparation Checklist",
        subtitle="Actionable pre-interview appearance & fit check",
        items=items,
    )


def handle_interview_prep(
    messages: Sequence[ChatMessage],
    user: Optional[UserContext],
    *,
    user_id: Optional[UUID] = None,
    preferred_occasions: Optional[Sequence[str]] = None,
    preferred_item_ids: Optional[Sequence[str]] = None,
    generate_outfit: Optional[object] = None,
    wardrobe_items: Optional[object] = None,
    user_state: Optional[object] = None,
    events: Optional[object] = None,
    weather_context: Optional[WeatherContext | str] = None,
    slot_to_swap: Optional[str] = None,
    include_alternatives: bool = False,
) -> AssistantReply:
    """Execute the adaptive Interview Appearance Preparation decision flow."""
    ctx = extract_interview_context(
        messages,
        slot_to_swap=slot_to_swap,
        include_alternatives=include_alternatives,
    )
    auth_profile = adaptive_support.read_authorized_profile(user)

    # Phase 2: Bounded missing-information policy.
    if (
        ctx.dress_code is None
        and not ctx.skipped_missing_info
        and not ctx.dress_code_already_asked
    ):
        wardrobe_count = len(user.wardrobe) if user and user.wardrobe else 0
        known_note = (
            f"I can see {wardrobe_count} item(s) in your wardrobe"
            if wardrobe_count > 0
            else "I don't see a complete wardrobe on file yet"
        )
        return adaptive_support.select_single_missing_question(
            question_text=(
                f"{known_note}. {_DRESS_CODE_QUESTION_MARKER} best so I can tailor the outfit and checklist?"
            ),
            options=[
                ClarificationOption(label="Corporate / Formal", value="corporate formal"),
                ClarificationOption(label="Business Casual", value="business casual"),
                ClarificationOption(label="Startup / Smart Casual", value="smart casual"),
            ],
            intent="outfit",
            include_skip=True,
        )

    # Merge hard profile exclusions with task-local exclusions.
    all_excluded_materials = list(
        dict.fromkeys(
            (*auth_profile.excluded_materials, *ctx.task_local_exclusions)
        )
    )
    effective_budget = ctx.task_local_budget or auth_profile.budget

    effective_user = user
    effective_wardrobe_repo = wardrobe_items
    effective_generate = generate_outfit
    effective_user_id = user_id

    if user is not None and (all_excluded_materials or auth_profile.excluded_colors or auth_profile.excluded_wardrobe_item_ids):
        filtered_wardrobe = adaptive_support.filter_excluded_wardrobe(
            user.wardrobe,
            excluded_materials=all_excluded_materials,
            excluded_colors=auth_profile.excluded_colors,
            excluded_item_ids=auth_profile.excluded_wardrobe_item_ids,
            disliked_colors=auth_profile.disliked_colors,
        )
        if len(filtered_wardrobe) != len(user.wardrobe):
            effective_user = user.model_copy(update={"wardrobe": filtered_wardrobe})
            effective_wardrobe_repo = EphemeralWardrobeItemRepository(filtered_wardrobe)
            effective_generate = None
            effective_user_id = None

    dc_label = _dress_code_label(ctx.dress_code)
    canonical_occasion = (
        "formal" if ctx.dress_code == "corporate_formal" else "office"
    )
    canonical_mood = (
        "formal"
        if ctx.dress_code == "corporate_formal"
        else ("casual" if ctx.dress_code == "smart_casual" else "classic")
    )

    outfit_cards, outfit_intel = tools.derive_canonical_outfit_recommendation(
        canonical_occasion,
        effective_user,
        user_id=effective_user_id,
        preferred_occasions=preferred_occasions,
        preferred_item_ids=preferred_item_ids,
        generate_outfit=effective_generate,
        wardrobe_items=effective_wardrobe_repo,
        user_state=user_state,
        events=events,
        mood=canonical_mood,
        weather_context=weather_context,
        slot_to_swap=ctx.slot_to_swap,
        include_alternatives=ctx.include_alternatives,
    )

    has_owned_outfit = outfit_intel.status == "success" and bool(outfit_cards)
    constraint_notes = adaptive_support.format_constraint_notes(
        excluded_materials=all_excluded_materials,
        disliked_colors=auth_profile.disliked_colors,
        budget=effective_budget,
        has_owned_items=has_owned_outfit,
    )

    cards: List[SuggestionCard] = []
    evidence_parts: list[str] = []

    if ctx.is_provisional:
        evidence_parts.append(
            "Provisional recommendation (employer dress code unconfirmed — defaulted to versatile business-casual)"
        )

    if has_owned_outfit:
        cards.extend(outfit_cards)
        item_names = outfit_cards[0].items or []
        evidence_parts.append(
            f"From your wardrobe ({', '.join(item_names[:4])}), this {dc_label} combination fits an interview setting"
        )
        comp = outfit_intel.outfitComposition
        missing_notes: list[str] = []
        if comp and not comp.outerwearIds and ctx.dress_code == "corporate_formal" and not ctx.no_blazer:
            missing_notes.append(
                "No blazer/outerwear found in your wardrobe — pair with a structured jacket if you have one, or keep your shirt crisp and tucked."
            )
        if comp and not comp.footwearIds:
            missing_notes.append(
                "No matching footwear found in your wardrobe — choose clean, closed-toe dress shoes or minimal loafers."
            )
        if ctx.no_blazer:
            if ctx.dress_code == "corporate_formal":
                missing_notes.append(
                    "Adjusted without a blazer as requested (note: corporate formal interviews typically expect a blazer — keep your collar crisp and trousers sharp)."
                )
            else:
                missing_notes.append(
                    "Adjusted without a blazer as requested — rely on clean collar structure and sharp trouser fit."
                )
        if missing_notes:
            cards.append(
                SuggestionCard(
                    kind="tip",
                    title="Practical Alternatives & Gaps",
                    subtitle="Honest gaps based on your current wardrobe",
                    items=missing_notes,
                    action="open_wardrobe",
                )
            )
    else:
        if outfit_cards:
            cards.append(outfit_cards[0])
        guide_title, guide_items = _general_interview_guidance(
            ctx.dress_code,
            no_blazer=ctx.no_blazer,
            provisional=ctx.is_provisional,
            constraint_notes=constraint_notes,
        )
        cards.append(
            SuggestionCard(
                kind="tip",
                title=guide_title,
                subtitle=(
                    "Provisional general guidance (no complete owned outfit in wardrobe yet)"
                    if ctx.is_provisional
                    else "General interview guidance (no complete owned outfit in wardrobe yet)"
                ),
                items=guide_items,
                action="open_outfit",
            )
        )
        evidence_parts.append(
            f"Your wardrobe does not yet have a complete matching outfit, so I'm sharing general {dc_label} interview guidance"
        )

    if constraint_notes:
        evidence_parts.append(
            "honoring your constraints (" + "; ".join(constraint_notes) + ")"
        )

    # Honest grooming & hair guidance (never invent face shape or hair type).
    if auth_profile.face_evidence:
        hair_cards = tools.recommend_hairstyle(effective_user)
        if hair_cards:
            top_hair = hair_cards[0]
            cards.append(
                SuggestionCard(
                    kind="hairstyle",
                    title=f"Interview Hair: {top_hair.title}",
                    subtitle=f"Grounded in your profile ({', '.join(auth_profile.face_evidence)})",
                    items=top_hair.items,
                    action="open_hairstyle",
                )
            )
        evidence_parts.append(
            f"grooming/hair aligned with your profile ({', '.join(auth_profile.face_evidence)})"
        )
    else:
        cards.append(
            SuggestionCard(
                kind="grooming",
                title="Grooming & Hair Basics",
                subtitle="No face or hair profile on file — universal tidy prep only (open studios for personalized advice)",
                items=[
                    "Keep hair neat and off the forehead/collar",
                    "Tidy facial hair edges or clean shave",
                    "Open Hairstyle or Grooming Studio for personalized recommendations",
                ],
                action="open_grooming",
            )
        )

    cards.append(_preparation_checklist(ctx, weather_context))

    clarifications: List[ClarificationOption] = []
    if ctx.dress_code != "corporate_formal":
        clarifications.append(
            ClarificationOption(label="Corporate / Formal", value="corporate formal")
        )
    if ctx.dress_code != "smart_casual":
        clarifications.append(
            ClarificationOption(label="Startup / Smart Casual", value="smart casual")
        )
    if has_owned_outfit:
        clarifications.append(
            ClarificationOption(label="Swap shoes", value="swap shoes")
        )
    if ctx.setting != "video":
        clarifications.append(
            ClarificationOption(label="Video interview", value="it is a video interview")
        )
    if not ctx.no_blazer:
        clarifications.append(
            ClarificationOption(label="No blazer", value="no blazer")
        )

    text = "; ".join(evidence_parts) + "."
    if text:
        text = text[0].upper() + text[1:]

    return AssistantReply(
        intent="outfit",
        text=text,
        cards=cards,
        clarifications=clarifications,
        outfitIntelligence=outfit_intel if has_owned_outfit else None,
    )
