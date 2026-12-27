"""Application use case — assistant card-interaction feedback (UC-23).

`SubmitAssistantCardFeedback` is the single client-facing signal input
(endpoint #17, `POST /v1/assistant/feedback`): one append-only
`learning_signals` row per call (tier 1, never idempotent — retries append).

The use case owns the interactionType → signal_type mapping. Only the two
contract interactions exist; the client can never name a `signal_type`
itself (M10 sole writer, PR-7). No card existence or ownership lookup:
assistant cards are ephemeral suggestions, so there is nothing to look up
and no card table exists.
"""

from __future__ import annotations

from typing import Optional
from uuid import UUID

from app.api.errors import ApiError, database_failure
from app.application.analysis import EphemeralGarmentAnalysis
from app.application.learning import mark_styled_today
from app.domain.ports.repositories import ActivityDayRepository, LearningSignalRepository
from app.models.schemas import (
    AssistantReply,
    ChatMessage,
    ClarificationOption,
    SuggestionCard,
    UserContext,
    WardrobeItem,
)

_INTERACTION_TO_SIGNAL_TYPE = {
    "opened": "suggestion_opened",
    "navigated": "assistant_navigation",
}


class SubmitAssistantCardFeedback:
    """Record one card interaction as a learning signal (endpoint #17)."""

    def __init__(
        self,
        *,
        signals: LearningSignalRepository,
        activity_days: Optional[ActivityDayRepository] = None,
    ) -> None:
        self._signals = signals
        self._activity_days = activity_days

    def __call__(
        self,
        *,
        user_id: UUID,
        card_id: Optional[str],
        card_title: Optional[str],
        interaction_type: str,
    ) -> str:
        """Persist the signal; returns the stored `signal_type`.

        Raises 422 for any interaction outside the frozen contract pair.
        The card reference is stored as the signal label (title preferred,
        then id); with neither supplied the interaction itself is the label
        so the append-only row always carries an honest, non-empty label.
        """
        signal_type = _INTERACTION_TO_SIGNAL_TYPE.get(interaction_type)
        if signal_type is None:
            raise ApiError(
                status_code=422,
                code="VALIDATION_ERROR",
                message="Some of the provided values are not valid. Please check your input.",
                details={
                    "field_errors": [
                        {
                            "field": "interactionType",
                            "error": "unknown value",
                            "allowed": sorted(_INTERACTION_TO_SIGNAL_TYPE),
                        }
                    ]
                },
            )
        label = card_title or card_id or interaction_type
        try:
            self._signals.insert_look_saved(
                user_id=user_id,
                signal_type=signal_type,
                label=label,
                context={"interaction_type": interaction_type},
            )
            if self._activity_days is not None:
                # M10-A: today's styled-day upsert rides this same commit.
                # Append-only behavior is unchanged — retries still append
                # another signal row while the day row stays one.
                mark_styled_today(activity_days=self._activity_days, user_id=user_id)
            self._signals.commit()
        except Exception:
            self._signals.rollback()
            raise database_failure()
        return signal_type


# --- Image-aware chat --------------------------------------------------------
# ponytail: single complementary-category lookup, extend only with a real
# gap (e.g. user-confirmed pairings), never a scoring engine.
_COMPLEMENTARY_CATEGORY = {
    "tops": ("bottoms", "footwear"),
    "bottoms": ("tops", "footwear"),
    "outerwear": ("tops", "bottoms"),
    "footwear": ("bottoms", "tops"),
    "accessories": ("tops", "outerwear"),
}

_MAX_WARDROBE_MATCHES = 3


def _match_wardrobe_items(
    wardrobe: list[WardrobeItem],
    *,
    category: str | None,
    color: str | None,
) -> list[tuple[WardrobeItem, str]]:
    """Match the observed garment against the caller's own wardrobe snapshot.

    Only items present in the supplied snapshot are ever returned, most
    relevant first: same-category items whose color shares a word with the
    observed color, then same-category rest, then favorites. Each match
    carries an honest reason naming the shared attribute. Empty when the
    category is unknown or nothing matches — never a fabricated item.
    """
    if not category or not wardrobe:
        return []
    same = [i for i in wardrobe if (i.category or "").strip().lower() == category]
    if not same:
        return []
    color_words = {w for w in (color or "").lower().split() if w}
    scored: list[tuple[int, int, str, WardrobeItem]] = []
    for item in same:
        item_words = {w for w in (item.color or "").lower().split() if w}
        color_hit = 1 if color_words and (color_words & item_words) else 0
        scored.append((-color_hit, 0 if item.isFavorite else 1, item.name.lower(), item))
    scored.sort()
    matches: list[tuple[WardrobeItem, str]] = []
    for _, _, _, item in scored[:_MAX_WARDROBE_MATCHES]:
        bits = [f"same category ({category})"]
        item_words = {w for w in (item.color or "").lower().split() if w}
        shared = sorted(color_words & item_words)
        if shared:
            bits.append(f"color match ({', '.join(shared)})")
        elif item.isFavorite:
            bits.append("one of your favorites")
        matches.append((item, "; ".join(bits)))
    return matches


def _describe_observation(snapshot: dict) -> str:
    """Grounded observation sentences from measured attributes only.

    Null attributes are omitted, never defaulted. Uncertain inferences are
    hedged ("looks like"); brand, price, and exact fabric composition are
    never claimed.
    """
    subject = snapshot.get("subcategory") or snapshot.get("category") or "garment"
    color = snapshot.get("color")
    pattern = snapshot.get("pattern")
    material = snapshot.get("material")
    style = snapshot.get("style")
    fit = snapshot.get("fit")
    bits = [f"I can see {subject}"]
    if color:
        bits[-1] += f" in {color}"
    bits[0] += " in this photo."
    if pattern and pattern.lower() != "solid":
        bits.append(f"The pattern reads as {pattern}.")
    if material:
        bits.append(f"The material looks like {material} from the photo.")
    if style:
        bits.append(f"The overall vibe is {style}.")
    if fit:
        bits.append(f"The fit appears {fit}.")
    confidence = snapshot.get("confidence") or 0.0
    if confidence < 0.6:
        bits.append(
            "I'm less certain about some details, so confirm the category "
            "before saving anything."
        )
    return " ".join(bits)


def _answer_for_photo_question(
    *,
    message: str,
    snapshot: dict,
    matches: list[tuple],
    style_type: str,
    has_wardrobe: bool,
) -> list[str]:
    """Build grounded paragraphs tailored to the caller's photo question."""
    q = (message or "").strip().lower()
    category = snapshot.get("category") or "piece"
    color = snapshot.get("color")
    style = snapshot.get("style")
    material = snapshot.get("material")
    fit = snapshot.get("fit")

    is_footwear_q = any(
        k in q for k in ("shoe", "shoes", "sneaker", "boot", "loafer", "footwear")
    )
    is_occasion_q = any(
        k in q
        for k in (
            "casual",
            "formal",
            "office",
            "interview",
            "wedding",
            "date",
            "dress up",
            "dress down",
        )
    )
    is_wardrobe_q = any(
        k in q for k in ("wardrobe", "match", "closest", "own", "pair")
    )
    is_detail_q = any(
        k in q
        for k in ("brand", "price", "cost", "fabric", "material", "color", "colour")
    )

    paragraphs = [_describe_observation(snapshot)]

    if is_footwear_q:
        if category == "footwear":
            paragraphs.append(
                f"This photo shows footwear{f' in {color}' if color else ''}; "
                "pair it with trousers or denim that keep the proportion clean."
            )
        else:
            tone = f"{color} " if color else ""
            footwear_matches = [m[0].name for m in matches if m[0].category == "footwear"]
            if footwear_matches:
                paragraphs.append(
                    f"For footwear with this {tone}{category}, your saved {', '.join(footwear_matches)} "
                    "would pair cleanly."
                )
            else:
                paragraphs.append(
                    f"For footwear with this {tone}{category}, clean neutral sneakers or "
                    "simple leather loafers/derbies will keep the tones balanced."
                )
    elif is_occasion_q:
        if "casual" in q or "dress down" in q:
            paragraphs.append(
                f"To make this {category} more casual, pair it with relaxed denim or chinos "
                "and unlined sneakers rather than structured tailoring."
            )
        else:
            style_note = f" (currently reads {style})" if style else " (formality is not fully clear from the photo)"
            fit_note = f" with a {fit} fit" if fit else ""
            paragraphs.append(
                f"For a sharper or more formal setting{style_note}, anchor this {category}{fit_note} "
                "with clean tailored trousers and structured leather footwear."
            )
    elif is_detail_q:
        observed_details = []
        if color:
            observed_details.append(f"color: {color}")
        if material:
            observed_details.append(f"apparent material: {material}")
        else:
            observed_details.append("exact material is not clearly visible")
        paragraphs.append(
            "Visible details from the photo — " + ", ".join(observed_details) + "."
        )
    elif is_wardrobe_q:
        if matches:
            names = ", ".join(m[0].name for m in matches)
            paragraphs.append(
                f"From your own wardrobe, the closest match{'es are' if len(matches) > 1 else ' is'} {names}."
            )
        elif has_wardrobe:
            paragraphs.append(
                "Nothing in your saved wardrobe closely matches this piece, "
                "so I'd style it with neutral staples you already own."
            )
        else:
            paragraphs.append(
                "Your wardrobe looks empty from here — add a few pieces and "
                "I can match this photo against clothes you actually own."
            )
        paragraphs.append(
            "What I can't tell from a photo: brand, price, or exact fabric."
        )
        return paragraphs

    if style_type:
        paragraphs.append(
            f"For your {style_type} style, this {category} is a workable base — "
            "keep the rest of the outfit in the same lane."
        )
    if matches:
        names = ", ".join(m[0].name for m in matches)
        paragraphs.append(
            f"From your own wardrobe, the closest match{'es are' if len(matches) > 1 else ' is'} "
            f"{names}."
        )
    elif has_wardrobe:
        paragraphs.append(
            "Nothing in your saved wardrobe closely matches this piece, "
            "so I'd style it with what you own rather than force a match."
        )
    else:
        paragraphs.append(
            "Your wardrobe looks empty from here — add a few pieces and "
            "I can match this photo against clothes you actually own."
        )

    complement = _COMPLEMENTARY_CATEGORY.get(snapshot.get("category") or "")
    if complement and not is_footwear_q:
        paragraphs.append(
            f"To complete the look, reach for {complement[0]} and "
            f"{complement[1]} that echo these tones."
        )
    paragraphs.append(
        "What I can't tell from a photo: brand, price, or exact fabric."
    )
    if not q:
        paragraphs.append("What would you like to know about this outfit?")
    return paragraphs


class ChatWithImage:
    """Answer one outfit-photo question with genuine vision measurement.

    Runs the ACTUAL uploaded bytes through the shared garment vision port
    (the same adapter as the garment passes — never a text placeholder),
    then grounds the reply in the measured snapshot plus the caller's own
    wardrobe snapshot. Stateless and ephemeral: bytes are hashed and
    discarded by the analysis use case, never persisted or logged.
    """

    def __init__(self, *, garment_port) -> None:
        self._garment_port = garment_port

    def __call__(
        self,
        *,
        image,
        message: str = "",
        history: list[ChatMessage] | None = None,
        user: UserContext | None = None,
    ) -> AssistantReply:
        snapshot = EphemeralGarmentAnalysis(garment_port=self._garment_port)(
            image=image
        )
        wardrobe = list(user.wardrobe) if user and user.wardrobe else []
        matches = _match_wardrobe_items(
            wardrobe,
            category=snapshot.get("category"),
            color=snapshot.get("color"),
        )
        style_type = (user.face.styleType if user and user.face else None) or ""

        paragraphs = _answer_for_photo_question(
            message=message,
            snapshot=snapshot,
            matches=matches,
            style_type=style_type,
            has_wardrobe=bool(wardrobe),
        )

        cards = [
            SuggestionCard(
                kind="outfit",
                title=f"Observed: {snapshot.get('subcategory') or snapshot.get('category') or 'garment'}",
                subtitle="Measured from your photo — null means not clearly visible.",
                items=[
                    f"{key}: {snapshot[key]}"
                    for key in ("category", "color", "pattern", "material", "style", "fit")
                    if snapshot.get(key)
                ],
            )
        ]
        for item, reason in matches:
            facts = [f"Category: {item.category}", f"Color: {item.color}"]
            if item.material:
                facts.append(f"Material: {item.material}")
            cards.append(
                SuggestionCard(
                    kind="wardrobe",
                    title=item.name,
                    subtitle=f"From your wardrobe — {reason}.",
                    items=facts,
                    action="open_wardrobe",
                )
            )

        return AssistantReply(
            intent="outfit_image",
            text=" ".join(paragraphs),
            cards=cards,
            clarifications=[
                ClarificationOption(
                    label="Closest wardrobe match?",
                    value="Which item in my wardrobe is the closest match?",
                ),
                ClarificationOption(
                    label="What shoes work?",
                    value="What shoes would work with this outfit?",
                ),
                ClarificationOption(
                    label="Make it casual?",
                    value="How can I make this outfit more casual?",
                ),
            ],
        )


def home_outfit_guard(record, task: str) -> AssistantReply | None:
    """Withhold unverifiable combinations, including after a profile change."""
    from app.domain.style_preferences import ExplicitStylePreferences

    prefs = record.preferences or {}
    explicit = ExplicitStylePreferences.from_preferences(prefs)
    if (explicit.excluded_garment_categories or explicit.excluded_materials
            or explicit.excluded_colors
            or explicit.never_recommend_aesthetics
            or any(prefs.get(key) for key in (
                "excluded_brands", "brand_exclusions", "avoid_brands",
                "avoid_categories", "avoid_materials", "excluded_materials",
                "excludedBrands", "avoidCategories", "avoidMaterials", "brandExclusions",
            ))):
        return AssistantReply(intent="outfit", text=(
            "I can’t verify every saved exclusion against these pieces. "
            "Review the garment details in Wardrobe before combining them."
        ))
    from app.domain.owner_context import OwnerContext
    budget = OwnerContext.from_preferences(prefs)
    if task == "outfit" and (
        any(prefs.get(k) is not None for k in ("min_budget", "minBudget", "maxBudget"))
        or (prefs.get("max_budget") is not None
            and (budget.max_budget is None or budget.budget_currency != "INR"))
    ):
        return AssistantReply(intent="outfit", text=(
            "I can’t verify your full spending constraints here. Try Build with Your Wardrobe for an owned-only outfit."
        ))
    return None


def hairstyle_ideas(record, face) -> AssistantReply:
    from app.ai.tools import recommend_hairstyle
    from app.domain.ports.repositories import scalar_attribute_provenance
    from app.models.schemas import FaceData

    proof = scalar_attribute_provenance(record.style_profile, "face_shape") or {}
    explicit = proof.get("source") in ("user", "user_explicit") or (
        proof.get("confirmed_by_user") is True and proof.get("confirmation_method") == "explicit"
    )
    if (not explicit or not (proof.get("observed_at") or proof.get("confirmed_at"))
            or not face or not face.faceShape):
        return AssistantReply(intent="hairstyle", text="Confirm your face shape in the guided hairstyle workflow first.")
    cards = recommend_hairstyle(UserContext(face=FaceData(
        faceShape=face.faceShape, styleType=face.styleType,
    )))
    return AssistantReply(
        intent="hairstyle",
        text="Ideas based on face shape. Check length, texture, density and upkeep with your stylist before cutting.",
        cards=[card.model_copy(update={"score": None}) for card in cards],
    )


def general_outfit(record, occasion, repository) -> AssistantReply:
    """Use the existing complete-look assembler. Catalogue IDs are never saved as owned IDs."""
    from app.application.candidate_retrieval import RetrieveProductCandidates
    from app.application.complete_looks import AssembleCompleteLooks

    from app.domain.owner_context import OwnerContext
    from app.domain.style_preferences import (
        item_matches_excluded_aesthetics,
        never_recommend_aesthetics_from_profile,
    )

    budget = OwnerContext.from_preferences(record.preferences or {})
    never_recommend = never_recommend_aesthetics_from_profile(record)
    item_exclusions = (record.preferences or {}).get("recommendation_exclusions", {})
    item_exclusions = item_exclusions if isinstance(item_exclusions, dict) else {}
    style = (record.style_profile or {}).get("style_type")
    if not style or not occasion:
        return AssistantReply(intent="outfit", text="Choose an occasion and style in the guided outfit builder.")
    result = AssembleCompleteLooks(RetrieveProductCandidates(repository))(
        target_occasion="office" if occasion == "business" else occasion,
        target_aesthetic=style, allow_wardrobe=False, include_synthetic=False, limit=3,
        max_budget=budget.max_budget, budget_currency=budget.budget_currency,
        never_recommend_aesthetics=never_recommend,
        excluded_catalog_item_ids=item_exclusions.get("catalog_item_ids", ()),
    )
    cards = []
    for look in result.looks:
        pieces = list(look.slots.values())
        if budget.max_budget is not None and (
            look.currency != budget.budget_currency or look.purchase_subtotal is None
            or look.purchase_subtotal > budget.max_budget
        ):
            continue
        if (not pieces or look.contains_synthetic_fixtures or look.unresolved_constraints
                or any(p.is_fixture or p.is_synthetic or p.source != "catalog" for p in pieces)
                or (never_recommend and any(
                    item_matches_excluded_aesthetics(
                        style_tags=(p.attributes or {}).get("style_tags"),
                        ffo_concepts=p.ffo_concepts,
                        excluded_aesthetics=never_recommend,
                    )
                    for p in pieces
                ))):
            continue
        cards.append(SuggestionCard(
            kind="outfit", referenceId=look.look_id, componentIds=[str(p.item_id) for p in pieces],
            title=f"{occasion.title()} option {len(cards) + 1}",
            subtitle=" · ".join(look.compatibility_reasons[:2]) or "Catalogue inspiration",
            items=[p.title for p in pieces],
        ))
    return AssistantReply(
        intent="outfit", cards=cards,
        text=("Catalogue ideas for your style and occasion. These pieces aren’t marked as owned."
              if cards else "No verified catalogue combination is available. Try Build with Your Wardrobe."),
    )
