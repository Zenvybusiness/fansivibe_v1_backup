"""AS04-C — Adaptive Wedding/Formal Event & Date/Evening Styling Journeys.

Reuses `adaptive_support.py` and existing domain tools (`derive_canonical_outfit_recommendation`,
`recommend_hairstyle`) without duplicating orchestration or recommendation ownership.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import List, Optional, Sequence
from uuid import UUID

from app.ai import adaptive_support, intent, tools
from app.domain.value_objects import WeatherContext
from app.models.schemas import (
    AssistantReply,
    ChatMessage,
    ClarificationOption,
    SuggestionCard,
    UserContext,
)

_WEDDING_TRIGGER_RE = re.compile(
    r"\b(wedding|reception|ceremony|gala|black\s+tie|formal\s+event|banquet)\b",
    re.IGNORECASE,
)
_DATE_TRIGGER_RE = re.compile(
    r"\b(date\s+night|first\s+date|dinner\s+date|date|anniversary|evening\s+out|night\s+out)\b",
    re.IGNORECASE,
)
_INTERVIEW_OR_OTHER_RE = re.compile(
    r"\b(interview|job\s+interview|flight|airport|vacation)\b",
    re.IGNORECASE,
)
_SKIP_RE = re.compile(
    r"\b(skip|not\s+sure|just\s+recommend|proceed|either|anything)\b",
    re.IGNORECASE,
)

_BLACK_TIE_RE = re.compile(r"\b(black\s+tie|tuxedo|gala|ultra\s+formal)\b", re.IGNORECASE)
_COCKTAIL_RE = re.compile(r"\b(cocktail|semi[- ]formal|dressy|evening\s+formal|make\s+it\s+more\s+formal|more\s+formal)\b", re.IGNORECASE)
_DAYTIME_FORMAL_RE = re.compile(r"\b(daytime|garden|beach|outdoor\s+formal)\b", re.IGNORECASE)

_CASUAL_VIBE_RE = re.compile(r"\b(casual|coffee|walk|daytime|relaxed|more\s+casual)\b", re.IGNORECASE)
_SMART_CASUAL_VIBE_RE = re.compile(r"\b(smart\s+casual|dinner|drinks|bistro|lounge)\b", re.IGNORECASE)
_DRESSY_VIBE_RE = re.compile(r"\b(dressy|upscale|fine\s+dining|anniversary|more\s+formal)\b", re.IGNORECASE)

_INDOOR_RE = re.compile(r"\b(indoor|ballroom|hotel|restaurant|inside)\b", re.IGNORECASE)
_OUTDOOR_RE = re.compile(r"\b(outdoor|garden|patio|terrace|beach|rooftop)\b", re.IGNORECASE)
_DAYTIME_RE = re.compile(r"\b(daytime|afternoon|morning|brunch)\b", re.IGNORECASE)
_EVENING_RE = re.compile(r"\b(evening|night|tonight)\b", re.IGNORECASE)

_GUEST_ROLE_RE = re.compile(r"\b(guest|attending)\b", re.IGNORECASE)
_HOST_ROLE_RE = re.compile(r"\b(groom|best\s+man|groomsman|host|bridal\s+party)\b", re.IGNORECASE)

_NO_BLAZER_RE = re.compile(r"\b(no\s+blazer|without\s+(?:a\s+)?blazer|no\s+jacket|no\s+suit)\b", re.IGNORECASE)
_ADD_LAYER_RE = re.compile(r"\b(add\s+layer|with\s+(?:a\s+)?(?:blazer|jacket|coat)|layering)\b", re.IGNORECASE)
_FOOTWEAR_PREF_RE = re.compile(r"\b(loafers?|sneakers?|boots?|derbies|oxfords?|dress\s+shoes?)\b", re.IGNORECASE)
_WEATHER_NOTE_RE = re.compile(r"\b(rain|rainy|cold|chilly|warm|hot|humid)\b", re.IGNORECASE)
_GROOMING_RE = re.compile(r"\b(grooming|hair|beard|shave)\b", re.IGNORECASE)

_QUESTION_MARKER = "fits best so I can tailor"


@dataclass(frozen=True)
class OccasionJourneyContext:
    domain: str  # "wedding_formal" | "date_evening"
    formality: Optional[str] = None
    venue: Optional[str] = None  # indoor | outdoor
    time_of_day: Optional[str] = None  # daytime | evening
    role: Optional[str] = None  # guest | party_or_host
    no_blazer: bool = False
    footwear_pref: Optional[str] = None
    weather_note: Optional[str] = None
    focus_grooming: bool = False
    skipped: bool = False
    question_asked: bool = False
    task_local_exclusions: tuple[str, ...] = ()
    task_local_budget: Optional[adaptive_support.BudgetConstraint] = None
    unsupported_constraints: tuple[str, ...] = ()

    @property
    def is_provisional(self) -> bool:
        return self.formality is None


def detect_occasion_journey(
    messages: Sequence[ChatMessage],
    classified_intent: str,
) -> Optional[str]:
    """Return 'wedding_formal', 'date_evening', or None."""
    if not messages or classified_intent in (
        intent.INTENT_NAVIGATE,
        intent.INTENT_GREETING,
        intent.INTENT_THANKS,
    ):
        return None

    last_user = ""
    for m in reversed(messages):
        if m.role == "user":
            last_user = m.content
            break
    if not last_user or _INTERVIEW_OR_OTHER_RE.search(last_user):
        return None

    if _WEDDING_TRIGGER_RE.search(last_user):
        return "wedding_formal"
    if _DATE_TRIGGER_RE.search(last_user):
        return "date_evening"

    for m in messages[:-1]:
        if m.role == "user":
            if _WEDDING_TRIGGER_RE.search(m.content):
                return "wedding_formal"
            if _DATE_TRIGGER_RE.search(m.content):
                return "date_evening"
    return None


def extract_occasion_context(
    messages: Sequence[ChatMessage],
    domain: str,
) -> OccasionJourneyContext:
    formality: Optional[str] = None
    venue: Optional[str] = None
    time_of_day: Optional[str] = None
    role: Optional[str] = None
    no_blazer = False
    footwear_pref: Optional[str] = None
    weather_note: Optional[str] = None
    focus_grooming = False
    skipped = False
    question_asked = False
    exclusions: list[str] = []
    budget: Optional[adaptive_support.BudgetConstraint] = None
    unsupported: list[str] = []

    for msg in messages:
        text = msg.content or ""
        if msg.role == "assistant":
            if _QUESTION_MARKER in text:
                question_asked = True
            continue

        if domain == "wedding_formal":
            if _BLACK_TIE_RE.search(text):
                formality = "black_tie"
                skipped = False
            elif _DAYTIME_FORMAL_RE.search(text):
                formality = "daytime_formal"
                skipped = False
            elif _COCKTAIL_RE.search(text):
                formality = "cocktail"
                skipped = False
        else:
            if _DRESSY_VIBE_RE.search(text):
                formality = "dressy"
                skipped = False
            elif _SMART_CASUAL_VIBE_RE.search(text):
                formality = "smart_casual"
                skipped = False
            elif _CASUAL_VIBE_RE.search(text):
                formality = "casual"
                skipped = False

        if _OUTDOOR_RE.search(text):
            venue = "outdoor"
        elif _INDOOR_RE.search(text):
            venue = "indoor"

        if _DAYTIME_RE.search(text):
            time_of_day = "daytime"
        elif _EVENING_RE.search(text):
            time_of_day = "evening"

        if _HOST_ROLE_RE.search(text):
            role = "party_or_host"
        elif _GUEST_ROLE_RE.search(text):
            role = "guest"

        if _NO_BLAZER_RE.search(text):
            no_blazer = True
        elif _ADD_LAYER_RE.search(text):
            no_blazer = False

        fw = _FOOTWEAR_PREF_RE.search(text)
        if fw:
            footwear_pref = fw.group(1).lower()

        wn = _WEATHER_NOTE_RE.search(text)
        if wn:
            weather_note = wn.group(1).lower()

        if _GROOMING_RE.search(text):
            focus_grooming = True

        if _SKIP_RE.search(text) and formality is None:
            skipped = True

        for mat in adaptive_support.parse_task_local_material_exclusions(text):
            if mat not in exclusions:
                exclusions.append(mat)

        parsed_budget = adaptive_support.parse_task_local_budget(text)
        if parsed_budget is not None:
            budget = parsed_budget

        for u in adaptive_support.detect_unsupported_constraints(text):
            if u not in unsupported:
                unsupported.append(u)

    return OccasionJourneyContext(
        domain=domain,
        formality=formality,
        venue=venue,
        time_of_day=time_of_day,
        role=role,
        no_blazer=no_blazer,
        footwear_pref=footwear_pref,
        weather_note=weather_note,
        focus_grooming=focus_grooming,
        skipped=skipped,
        question_asked=question_asked,
        task_local_exclusions=tuple(exclusions),
        task_local_budget=budget,
        unsupported_constraints=tuple(unsupported),
    )


def _general_event_guide(
    ctx: OccasionJourneyContext,
    constraint_notes: list[str],
) -> tuple[str, list[str]]:
    if ctx.domain == "wedding_formal":
        if ctx.formality == "black_tie":
            title = "Black-Tie / Formal Event Guide"
            items = [
                "Suiting: Dark tuxedo or formal evening suit with crisp white dress shirt",
                "Footwear: Polished black patent or calfskin oxfords",
            ]
        elif ctx.formality == "daytime_formal":
            title = "Daytime / Outdoor Formal Guide"
            items = [
                "Base: Breathable tailored suit or light blazer with crisp shirt",
                "Footwear: Leather loafers or derbies suited to outdoor terrain",
            ]
        else:
            title = (
                "Provisional Wedding / Formal Guide (Cocktail Default)"
                if ctx.is_provisional
                else "Cocktail / Semi-Formal Event Guide"
            )
            items = [
                "Base: Tailored dark or navy suit/trousers with a crisp collared shirt",
                "Layer: Structured blazer (or neat shirt-only if no blazer)"
                if not ctx.no_blazer
                else "Layer: Skipped blazer per preference — choose a structured, well-pressed shirt",
                f"Footwear: {ctx.footwear_pref.title()} or clean leather dress shoes"
                if ctx.footwear_pref
                else "Footwear: Clean leather derbies or loafers",
            ]
    else:
        if ctx.formality == "dressy":
            title = "Dressy Evening Date Guide"
            items = [
                "Top: Tailored button-down or fine knit in a deep, clean tone",
                "Bottom: Dark tailored trousers",
                "Layer: Structured blazer or sleek overshirt"
                if not ctx.no_blazer
                else "Layer: Skipped blazer — rely on clean knit/collar drape",
            ]
        elif ctx.formality == "casual":
            title = "Casual Date / Coffee Guide"
            items = [
                "Top: Clean fitted tee, polo, or relaxed overshirt",
                "Bottom: Well-fitting chinos or dark, clean denim",
                f"Footwear: {ctx.footwear_pref.title()}"
                if ctx.footwear_pref
                else "Footwear: Clean minimalist sneakers or suede loafers",
            ]
        else:
            title = (
                "Provisional Date Night Guide (Smart-Casual Default)"
                if ctx.is_provisional
                else "Smart-Casual Date & Evening Guide"
            )
            items = [
                "Top: Crisp oxford, linen button-down, or clean knit polo",
                "Bottom: Tailored chinos or dark trousers",
                f"Footwear: {ctx.footwear_pref.title()}"
                if ctx.footwear_pref
                else "Footwear: Clean loafers or minimalist leather sneakers",
            ]
    if constraint_notes:
        items.append("Respecting your constraints: " + "; ".join(constraint_notes))
    return title, items


def _event_checklist(
    ctx: OccasionJourneyContext,
    weather_context: Optional[WeatherContext | str],
) -> SuggestionCard:
    items = [
        "Garments: Steam/press outfit and check fit in natural light",
        "Footwear: Clean and condition shoes before heading out",
        "Grooming: Tidy hair/facial hair edges and keep fragrance subtle",
    ]
    if ctx.venue == "outdoor" or ctx.weather_note in ("rain", "rainy", "cold", "chilly"):
        items.append(
            "Weather & venue: Bring an outer layer/umbrella and choose weather-safe soles"
        )
    elif ctx.venue == "indoor":
        items.append("Venue: Breathable base layer for indoor climate comfort")
    if isinstance(weather_context, WeatherContext):
        items.append(
            f"Weather check: {int(round(weather_context.temperature_c))}°C ({weather_context.condition_text})"
        )
    title = (
        "Event Preparation Checklist"
        if ctx.domain == "wedding_formal"
        else "Date Preparation Checklist"
    )
    return SuggestionCard(
        kind="tip",
        title=title,
        subtitle="Actionable pre-event appearance & comfort check",
        items=items,
    )


def handle_occasion_journey(
    domain: str,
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
    """Execute adaptive Wedding/Formal or Date/Evening decision flow."""
    ctx = extract_occasion_context(messages, domain)
    auth_profile = adaptive_support.read_authorized_profile(user)
    has_wardrobe = bool(user and user.wardrobe)

    # Bounded single-question gate when guest/snapshot wardrobe is empty and formality is unknown.
    # Never bypass authoritative authenticated wardrobe repository checks (which may have items or fail).
    if (
        not has_wardrobe
        and ctx.formality is None
        and not ctx.skipped
        and not ctx.question_asked
        and not (user_id is not None and wardrobe_items is not None)
    ):
        if domain == "wedding_formal":
            return adaptive_support.select_single_missing_question(
                question_text=(
                    f"I don't see a complete wardrobe on file yet. Which dress code or setting {_QUESTION_MARKER} the event?"
                ),
                options=[
                    ClarificationOption(label="Black Tie / Formal", value="black tie"),
                    ClarificationOption(label="Cocktail / Semi-Formal", value="cocktail"),
                    ClarificationOption(label="Daytime / Outdoor", value="daytime outdoor"),
                ],
                intent="outfit",
                include_skip=True,
            )
        return adaptive_support.select_single_missing_question(
            question_text=(
                f"I don't see a complete wardrobe on file yet. Which vibe {_QUESTION_MARKER} your date?"
            ),
            options=[
                ClarificationOption(label="Casual / Coffee", value="casual coffee"),
                ClarificationOption(label="Smart Casual / Dinner", value="smart casual dinner"),
                ClarificationOption(label="Dressy / Evening", value="dressy evening"),
            ],
            intent="outfit",
            include_skip=True,
        )

    all_excluded_materials = list(
        dict.fromkeys((*auth_profile.excluded_materials, *ctx.task_local_exclusions))
    )
    effective_budget = ctx.task_local_budget or auth_profile.budget
    effective_user, effective_wardrobe_repo, effective_generate, effective_user_id = (
        adaptive_support.apply_wardrobe_exclusions(
            user,
            excluded_materials=all_excluded_materials,
            excluded_colors=auth_profile.excluded_colors,
            excluded_item_ids=auth_profile.excluded_wardrobe_item_ids,
            disliked_colors=auth_profile.disliked_colors,
            wardrobe_items=wardrobe_items,
            generate_outfit=generate_outfit,
            user_id=user_id,
        )
    )

    if domain == "wedding_formal":
        canonical_occasion = "formal"
        canonical_mood = "formal" if ctx.formality == "black_tie" else "classic"
        occasion_label = "Event"
    else:
        canonical_occasion = (
            "formal"
            if ctx.formality == "dressy"
            else ("casual" if ctx.formality == "casual" else "date")
        )
        canonical_mood = (
            "formal"
            if ctx.formality == "dressy"
            else ("casual" if ctx.formality == "casual" else "classic")
        )
        occasion_label = "Date"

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
        slot_to_swap=slot_to_swap,
        include_alternatives=include_alternatives,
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
        default_note = (
            "without assuming black tie or cultural dress"
            if domain == "wedding_formal"
            else "defaulted to versatile smart-casual"
        )
        evidence_parts.append(f"Provisional recommendation ({default_note})")

    if has_owned_outfit:
        cards.extend(outfit_cards)
        item_names = outfit_cards[0].items or []
        evidence_parts.append(
            f"From your wardrobe ({', '.join(item_names[:4])}), selected for your {occasion_label.lower()} setting"
        )
        tradeoffs: list[str] = []
        if ctx.no_blazer:
            tradeoffs.append("Adjusted without a blazer/jacket per your preference.")
        if ctx.footwear_pref:
            tradeoffs.append(f"Footwear preference noted: {ctx.footwear_pref}.")
        if ctx.weather_note:
            tradeoffs.append(f"Weather/comfort note applied: {ctx.weather_note}.")
        if tradeoffs:
            cards.append(
                SuggestionCard(
                    kind="tip",
                    title="Practical Alternatives & Trade-offs",
                    subtitle="Tailored adjustments for your setting",
                    items=tradeoffs,
                    action="open_wardrobe",
                )
            )
    else:
        if outfit_cards:
            cards.append(outfit_cards[0])
        guide_title, guide_items = _general_event_guide(ctx, constraint_notes)
        cards.append(
            SuggestionCard(
                kind="tip",
                title=guide_title,
                subtitle=(
                    "Provisional general guidance (no complete owned outfit in wardrobe yet)"
                    if ctx.is_provisional
                    else "General guidance (no complete owned outfit in wardrobe yet)"
                ),
                items=guide_items,
                action="open_outfit",
            )
        )
        evidence_parts.append(
            f"Your wardrobe does not yet have a complete matching outfit, so I'm sharing general {occasion_label.lower()} guidance"
        )

    if constraint_notes:
        evidence_parts.append(
            "honoring your constraints (" + "; ".join(constraint_notes) + ")"
        )

    if ctx.unsupported_constraints:
        evidence_parts.append(
            "limitation: I cannot automatically verify or enforce "
            + ", ".join(ctx.unsupported_constraints)
            + " from your wardrobe data"
        )

    grooming_card, grooming_ev = adaptive_support.build_grooming_and_hair_card(
        effective_user,
        auth_profile,
        occasion_label=occasion_label,
    )
    cards.append(grooming_card)
    if grooming_ev:
        evidence_parts.append(grooming_ev)

    cards.append(_event_checklist(ctx, weather_context))

    clarifications: List[ClarificationOption] = []
    if domain == "wedding_formal":
        if ctx.formality != "black_tie":
            clarifications.append(ClarificationOption(label="Black Tie", value="black tie"))
        if ctx.formality != "cocktail":
            clarifications.append(ClarificationOption(label="Cocktail", value="cocktail"))
        if ctx.venue != "outdoor":
            clarifications.append(ClarificationOption(label="Outdoor venue", value="outdoor venue"))
    else:
        if ctx.formality != "casual":
            clarifications.append(ClarificationOption(label="More casual", value="more casual"))
        if ctx.formality != "dressy":
            clarifications.append(ClarificationOption(label="More formal", value="make it more formal"))
        if not ctx.no_blazer:
            clarifications.append(ClarificationOption(label="No blazer", value="no blazer"))

    if has_owned_outfit:
        clarifications.append(ClarificationOption(label="Swap shoes", value="swap shoes"))

    text = "; ".join(evidence_parts) + "."
    if text:
        text = text[0].upper() + text[1:]

    return AssistantReply(
        intent="outfit",
        text=text,
        cards=cards,
        clarifications=clarifications,
        outfitIntelligence=outfit_intel,
    )
