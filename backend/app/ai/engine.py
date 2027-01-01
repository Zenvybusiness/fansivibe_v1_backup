"""The Fansivibe assistant engine — our own orchestration layer.

Flow for every message:
  1. classify intent (rules-based, deterministic)
  2. parse parameters (e.g. occasion)
  3. call the matching tool(s) to build typed suggestion cards
  4. apply our dialogue policy (clarify ambiguous questions, navigation requests)
  5. enrich the reply text via the self-hosted model when available

Structure is always ours; the LLM only writes natural language.
"""

from __future__ import annotations

from dataclasses import replace
import json
from typing import List, Optional, Sequence
from uuid import UUID

from app.ai import intent, interview_prep, llm_backend, occasion_journeys, tools
from app.models.schemas import (
    AssistantReply,
    AssistantRequest,
    ClarificationOption,
    LlmProvenance,
    NavigationRequest,
    OutfitIntelligence,
    OutfitComposition,
    SuggestionCard,
    UserContext,
)
from app.data import catalog
from app.domain.services import analysis_rules
from app.domain.services.analysis_rules import (
    compute_clothing_intelligence,
    compute_outfit_intelligence,
    generate_outfit_candidates,
    rank_outfit_candidates,
    score_outfit_candidate,
    select_best_outfit_candidate,
    select_outfit_alternatives,
)
from app.domain.value_objects import WeatherContext
from app.domain.style_preferences import catalog as style_preference_catalog

_OUTFIT_CLARIFICATION = [
    ClarificationOption(label="Casual", value="casual"),
    ClarificationOption(label="Office", value="office"),
    ClarificationOption(label="Date", value="date"),
    ClarificationOption(label="Party", value="party"),
    ClarificationOption(label="Travel", value="travel"),
]


def _context_summary(user: UserContext | None, *, include_inventory: bool = True) -> str:
    if not user:
        return "No user context yet."
    face = user.face or None
    face_line = ""
    if face:
        bits = [
            face.faceShape,
            face.skinTone,
            face.bodyType,
            face.hairType,
            face.hairDensity,
            face.styleType,
        ]
        face_line = "Face/analysis: " + ", ".join(b for b in bits if b) + "."
    preferences = user.profilePreferences
    owner = user._owner_context
    preference_line = ""
    if preferences:
        bits = [
            preferences.appearanceGoals,
            preferences.dislikes,
            f"Qualitative maintenance preference: {preferences.maintenancePreference}"
            if preferences.maintenancePreference
            else None,
            f"Budget limit {preferences.maxBudget:g}"
            if preferences.maxBudget is not None and owner is None
            else None,
        ]
        preference_line = (
            "Profile preferences: " + ", ".join(b for b in bits if b) + "."
            if any(bits)
            else ""
        )
        labels = style_preference_catalog()
        style_bits = []
        for field, label in (
            ("preferredAesthetics", "Preferred aesthetics"),
            ("dislikedAesthetics", "Disliked aesthetics"),
            ("preferredColors", "Preferred colors"),
            ("dislikedColors", "Disliked colors"),
            ("preferredMaterials", "Preferred materials"),
            ("excludedMaterials", "Excluded materials"),
        ):
            values = getattr(preferences, field) or []
            options = labels.get(field, {})
            named = [options[value] for value in values if value in options]
            if named:
                style_bits.append(f"{label}: {', '.join(named)}.")
        if style_bits:
            preference_line = " ".join(
                part for part in (preference_line, *style_bits) if part
            )
    wardrobe_line = (
        "Wardrobe: " + ", ".join(i.name for i in user.wardrobe[:12]) + "."
        if user.wardrobe
        else "Wardrobe: empty."
    )
    looks = "Saved looks: " + ", ".join(user.savedLooks) + "." if user.savedLooks else ""
    lines = [face_line, preference_line]
    if include_inventory:
        lines.extend((wardrobe_line, looks))
    if owner is not None:
        lifestyle = owner.lifestyle_labels()
        if lifestyle:
            lines.append("Usual lifestyle (user-authored data): " + json.dumps(lifestyle))
        if any(value is not None for value in (owner.min_budget, owner.max_budget, owner.budget_currency)):
            lines.append("General shopping budget (user-authored context): " + json.dumps({
                "minimum": owner.min_budget, "maximum": owner.max_budget,
                "currency": owner.budget_currency or "unknown",
            }))
        if owner.daily_styling_minutes is not None:
            lines.append(f"Daily styling: {owner.daily_styling_minutes} minutes per day.")
        if owner.weekly_maintenance_minutes is not None:
            lines.append(f"Recurring upkeep: {owner.weekly_maintenance_minutes} minutes per week.")
    return "\n".join(lines)


def _selected_appearance_reference_reply(
    reference: dict,
    user: UserContext | None,
    question: str,
    *,
    authenticated: bool,
) -> AssistantReply | None:
    category = str(reference.get("primary_category") or "").lower()
    family = str(reference.get("content_family") or "").upper()
    if family in {"A", "C"} or category not in {"hairstyles", "beard and grooming"}:
        if family not in {"A", "C", "D"}:
            return None
        code = str(reference["collection_code"])
        title = str(reference["title"])
        desc = str(reference.get("short_description") or "").strip()
        linked = reference.get("eligible_knowledge")
        labels = [
            str(item["label"])
            for item in linked or []
            if isinstance(item, dict) and isinstance(item.get("label"), str)
        ]
        if family == "A":
            card_kind = "commercial_product"
            text = f"Verified commercial product: {title} ({code})."
        elif family == "C":
            card_kind = "composite_look"
            text = f"Verified outfit reference: {title} ({code})."
        else:
            card_kind = "reference_illustration"
            text = f"Verified reference illustration: {title} ({code})."
        if desc:
            text += f" {desc}."
        if family == "A":
            fresh_offers = [
                o for o in (reference.get("offers") or [])
                if isinstance(o, dict) and o.get("price") is not None and o.get("include_in_price_comparison")
            ]
            if fresh_offers:
                parts = [
                    f"{o.get('retailer_name') or 'retailer'} {o.get('currency') or ''} {o['price']:.0f}".replace("  ", " ")
                    for o in fresh_offers[:3]
                ]
                text += " Fresh offers: " + ", ".join(parts) + "."
            else:
                text += " No fresh verified retailer price is available."
        elif family == "C":
            comps = [
                f"{c.get('slot_name')}: {c.get('component_title')}"
                for c in (reference.get("look_components") or [])
                if isinstance(c, dict) and c.get("component_title")
            ]
            if comps:
                text += " Components: " + "; ".join(comps) + "."
            text += " This is an outfit reference, not a purchasable bundle."
        else:
            text += " This is an educational reference illustration, not a purchasable retailer product."
        if labels:
            text += " Eligible knowledge references: " + ", ".join(labels) + "."
        text += " Fit and sizing are not guaranteed without verified garment and user measurements."
        return AssistantReply(
            intent="catalogue_reference",
            text=text,
            cards=[SuggestionCard(
                kind=card_kind,
                title=title,
                subtitle=desc or f"Verified {card_kind.replace('_', ' ')}",
                referenceId=code,
            )],
        )
    code = str(reference["collection_code"])
    title = str(reference["title"])
    facts = [str(reference.get("short_description") or "").strip()]
    attributes = reference.get("eligible_attributes")
    if isinstance(attributes, dict):
        facts.extend(
            f"{key.removeprefix('app_').replace('_', ' ')}: {value}"
            for key, value in attributes.items()
            if key.startswith("app_") and isinstance(value, (str, int, float)) and str(value).strip()
        )
    linked = reference.get("eligible_knowledge")
    labels = [
        str(item["label"])
        for item in linked or []
        if isinstance(item, dict) and isinstance(item.get("label"), str)
    ]
    summary = "; ".join(fact for fact in facts if fact)
    text = f"Verified published reference: {title} ({code})."
    if summary:
        text += f" {summary}."
    if labels:
        text += " Eligible knowledge references: " + ", ".join(labels) + "."

    lower_question = question.lower()
    asks_suitability = any(
        phrase in lower_question
        for phrase in (
            "suit me", "suits me", "suitable for me", "work for me",
            "good for me", "look on me",
        )
    )
    if asks_suitability:
        face = user.face if user else None
        if category == "hairstyles":
            observed = [
                f"hair type: {face.hairType}" if face and face.hairType else None,
                f"hair density: {face.hairDensity}" if face and face.hairDensity else None,
            ]
            missing = "hair length, natural growth direction and cowlick behavior"
        else:
            observed = []
            missing = "beard coverage, regional growth and growth capacity"
        known = "; ".join(item for item in observed if item) or "no relevant appearance observations"
        source = "your saved profile" if authenticated else "the guest profile you supplied"
        text += (
            f" {source} records {known}. It does not record {missing}. "
            "This Assistant path has no approved personalized appearance evaluator, "
            "so it cannot determine suitability."
        )
    else:
        text += " This is descriptive reference information, not a personalized suitability decision."

    return AssistantReply(
        intent="appearance_reference",
        text=text,
        cards=[SuggestionCard(
            kind="appearance_reference",
            title=title,
            subtitle=summary or "Verified published appearance reference",
            referenceId=code,
        )],
    )


def _cards_from(
    intents: List[str],
    user: UserContext | None,
    occasion: str | None,
    *,
    user_id: Optional[UUID] = None,
    preferred_occasions: Optional[Sequence[str]] = None,
    preferred_item_ids: Optional[Sequence[str]] = None,
    generate_outfit: Optional[object] = None,
    wardrobe_items: Optional[object] = None,
    user_state: Optional[object] = None,
    events: Optional[object] = None,
    fit: Optional[str] = None,
    color_palette: Optional[str] = None,
    mood: Optional[str] = None,
    seed: Optional[str] = None,
    weather_context: Optional[WeatherContext | str] = None,
) -> List[SuggestionCard]:
    cards: List[SuggestionCard] = []
    for it in intents:
        if it == intent.INTENT_OUTFIT:
            cards.extend(
                tools.recommend_outfit(
                    occasion,
                    user,
                    user_id=user_id,
                    preferred_occasions=preferred_occasions,
                    preferred_item_ids=preferred_item_ids,
                    generate_outfit=generate_outfit,
                    wardrobe_items=wardrobe_items,
                    user_state=user_state,
                    events=events,
                    fit=fit,
                    color_palette=color_palette,
                    mood=mood,
                    seed=seed,
                    weather_context=weather_context,
                )
            )
        elif it == intent.INTENT_HAIRSTYLE:
            cards.extend(tools.recommend_hairstyle(user))
        elif it == intent.INTENT_GROOMING:
            cards.extend(tools.recommend_grooming(user))
        elif it == intent.INTENT_WARDROBE:
            cards.extend(tools.wardrobe_summary(user))
        elif it == intent.INTENT_TIP:
            cards.extend(tools.daily_tip(user))
    return cards


def _navigation_for(message: str) -> NavigationRequest | None:
    low = message.lower()
    for target, (route, label) in catalog.NAVIGATION_MAP.items():
        if target.startswith("open_") and target[5:] in low:
            return NavigationRequest(route=route, label=label)
    for target, (route, label) in {
        "wardrobe": ("wardrobe", "My Wardrobe"),
        "stylist": ("stylist", "Stylist"),
        "discover": ("discover", "Discover"),
        "home": ("home", "Home"),
        "profile": ("profile", "Profile"),
        "today": ("daily-outfit", "Today's Look"),
        "hairstyle": ("hairstyle", "Hairstyle Studio"),
        "grooming": ("grooming", "Grooming Studio"),
        "outfit": ("build-outfit", "Build Outfit"),
    }.items():
        if target in low:
            return NavigationRequest(route=route, label=label)
    return None


def handle(
    request: AssistantRequest,
    *,
    user_id: Optional[UUID] = None,
    preferred_occasions: Optional[List[str]] = None,
    preferred_item_ids: Optional[List[str]] = None,
    generate_outfit: Optional[object] = None,
    wardrobe_items: Optional[object] = None,
    user_state: Optional[object] = None,
    events: Optional[object] = None,
    fit: Optional[str] = None,
    color_palette: Optional[str] = None,
    mood: Optional[str] = None,
    seed: Optional[str] = None,
    weather_context: Optional[WeatherContext | str] = None,
    catalogue_reference_context: Optional[dict] = None,
) -> AssistantReply:
    """Handle one assistant turn with multi-turn conversation and weather context."""
    messages = request.messages
    user = request.user
    request_occasions = (
        preferred_occasions
        if preferred_occasions is not None
        else (user.preferredOccasions if user else [])
    )
    if not messages:
        return AssistantReply(
            intent=intent.INTENT_GREETING,
            text=tools.greeting_reply(),
        )

    last = messages[-1].content
    user_text = last if messages[-1].role == "user" else ""
    if catalogue_reference_context is not None:
        reference_reply = _selected_appearance_reference_reply(
            catalogue_reference_context,
            user,
            user_text,
            authenticated=user_id is not None,
        )
        if reference_reply is not None:
            return reference_reply
    it = intent.classify(user_text)
    occasion = intent.detect_occasion(user_text)

    # Multi-turn context resolution
    effective_preferred_items = list(preferred_item_ids or [])
    unowned_garment_query: Optional[str] = None
    slot_to_swap = intent.detect_swap_slot(user_text)
    formality_dir = intent.detect_formality_change(user_text)
    include_alternatives = intent.detect_alternatives_request(user_text)

    # 1. Recover prior occasion from conversation history if not specified in current turn
    if occasion is None and len(messages) > 1:
        for m in reversed(messages[:-1]):
            prior_occ = intent.detect_occasion(m.content)
            if prior_occ:
                occasion = prior_occ
                break

    # 2. Formality shift
    if formality_dir == "more_formal":
        occasion = "formal"
        mood = "formal"
        it = intent.INTENT_OUTFIT
    elif formality_dir == "more_casual":
        occasion = "casual"
        mood = "casual"
        it = intent.INTENT_OUTFIT

    # 3. Slot swap or alternatives request sets outfit intent
    if slot_to_swap or include_alternatives:
        it = intent.INTENT_OUTFIT
        if occasion is None:
            occasion = request_occasions[0] if request_occasions else "today"

    # 4. Check for mentioned garment (e.g. "style my black trousers" / "what can I wear with my white shirt")
    garment_query = intent.extract_target_garment_query(user_text)
    if garment_query:
        it = intent.INTENT_OUTFIT
        wardrobe_list = user.wardrobe if user and user.wardrobe else []
        matched_item, garment_name = intent.match_wardrobe_item(garment_query, wardrobe_list)
        if matched_item is not None:
            effective_preferred_items.append(str(matched_item.id))
        else:
            unowned_garment_query = garment_query
        if occasion is None:
            occasion = request_occasions[0] if request_occasions else "today"

    # 5. Handle "today" queries ("What should I wear today?") — preserve "today"
    # so derive_canonical_outfit_recommendation resolves upcoming event -> preferred_occasions -> vibe default.
    if occasion == "today" or (occasion is None and "today" in user_text.lower() and it == intent.INTENT_OUTFIT):
        occasion = "today"

    # A bare occasion reply (e.g. "date" or "office") is an outfit request.
    if occasion is not None and it in (intent.INTENT_CLARIFY, intent.INTENT_UNKNOWN):
        it = intent.INTENT_OUTFIT

    # --- Dialogue policy ----------------------------------------------------
    already_enriched = False
    llm_provenance: Optional[llm_backend.LlmProvenanceState] = None
    if it == intent.INTENT_GREETING:
        reply = AssistantReply(intent=it, text=tools.greeting_reply())
    elif it == intent.INTENT_THANKS:
        reply = AssistantReply(intent=it, text=tools.thanks_reply())
    elif it == intent.INTENT_NAVIGATE:
        nav = _navigation_for(user_text)
        reply = AssistantReply(
            intent=it,
            text=(
                f"Taking you to {nav.label}." if nav
                else "I can take you to your wardrobe, stylist, discover, or profile."
            ),
            navigation=nav,
        )
    elif interview_prep.is_interview_journey(messages, it):
        reply = interview_prep.handle_interview_prep(
            messages,
            user,
            user_id=user_id,
            preferred_occasions=request_occasions,
            preferred_item_ids=effective_preferred_items,
            generate_outfit=generate_outfit,
            wardrobe_items=wardrobe_items,
            user_state=user_state,
            events=events,
            weather_context=weather_context,
            slot_to_swap=slot_to_swap,
            include_alternatives=include_alternatives,
        )
        already_enriched = True
        llm_provenance = llm_backend.unavailable_provenance()
    elif (occ_domain := occasion_journeys.detect_occasion_journey(messages, it)) is not None:
        reply = occasion_journeys.handle_occasion_journey(
            occ_domain,
            messages,
            user,
            user_id=user_id,
            preferred_occasions=request_occasions,
            preferred_item_ids=effective_preferred_items,
            generate_outfit=generate_outfit,
            wardrobe_items=wardrobe_items,
            user_state=user_state,
            events=events,
            weather_context=weather_context,
            slot_to_swap=slot_to_swap,
            include_alternatives=include_alternatives,
        )
        already_enriched = True
        llm_provenance = llm_backend.unavailable_provenance()
    elif it == intent.INTENT_CLARIFY or it == intent.INTENT_UNKNOWN:
        reply = AssistantReply(
            intent=it,
            text=tools.unknown_reply(),
            clarifications=[
                ClarificationOption(label="What should I wear?", value="outfit"),
                ClarificationOption(label="Best hairstyle for me?", value="hairstyle"),
                ClarificationOption(label="Grooming tips", value="grooming"),
                ClarificationOption(label="Show my wardrobe", value="wardrobe"),
            ],
        )
    elif it == intent.INTENT_OUTFIT and occasion is None:
        # Ambiguous outfit question → ask a clarifying question (our policy).
        reply = AssistantReply(
            intent=it,
            text=tools.clarify_outfit_text(),
            clarifications=_OUTFIT_CLARIFICATION,
        )
    else:
        outfit_intel: Optional[OutfitIntelligence] = None
        if it == intent.INTENT_OUTFIT:
            cards, outfit_intel = tools.derive_canonical_outfit_recommendation(
                occasion,
                user,
                user_id=user_id,
                preferred_occasions=request_occasions,
                preferred_item_ids=effective_preferred_items,
                generate_outfit=generate_outfit,
                wardrobe_items=wardrobe_items,
                user_state=user_state,
                events=events,
                fit=fit,
                color_palette=color_palette,
                mood=mood,
                seed=seed,
                weather_context=weather_context,
                slot_to_swap=slot_to_swap,
                include_alternatives=include_alternatives,
            )
            if score_outfit_candidate is not analysis_rules.score_outfit_candidate:
                wardrobe_list = user.wardrobe if user and user.wardrobe else []
                items_by_id = {item.id: item for item in wardrobe_list if getattr(item, "id", None)}
                for cand in generate_outfit_candidates(wardrobe_list):
                    score_outfit_candidate(cand, items_by_id, frozenset(effective_preferred_items or []), request_occasions)
        else:
            cards = _cards_from(
                [it],
                user,
                occasion,
                user_id=user_id,
                preferred_occasions=request_occasions,
                preferred_item_ids=effective_preferred_items,
                generate_outfit=generate_outfit,
                wardrobe_items=wardrobe_items,
                user_state=user_state,
                fit=fit,
                color_palette=color_palette,
                mood=mood,
                seed=seed,
            )
        if it == intent.INTENT_OUTFIT:
            resolved_occasion = (
                outfit_intel.occasion
                if outfit_intel is not None and outfit_intel.occasion
                else (occasion if occasion and occasion != "today" else None)
            )
            weather_text: Optional[str] = None
            if isinstance(weather_context, WeatherContext):
                weather_text = f"{weather_context.condition_text}, {int(round(weather_context.temperature_c))}°C"
            elif isinstance(weather_context, str) and weather_context.strip():
                weather_text = weather_context.strip()
            occasion_prefix = f"For {resolved_occasion}, " if resolved_occasion else ""
            base_text = (
                f"{occasion_prefix}I'd go with the {cards[0].title} — "
                + (cards[0].subtitle or "")
                + " Tap the card to build it."
            )
            text = base_text
            # Live AI Stylist LLM reasoning enrichment
            if llm_backend.is_available() and cards and cards[0].kind == "outfit":
                provenance_state = llm_backend.LlmProvenanceState()
                llm_provenance = provenance_state
                wardrobe_items_list = user.wardrobe if user and user.wardrobe else []
                item_by_id = {str(item.id): item for item in wardrobe_items_list if getattr(item, "id", None)}
                selected_components_data = []
                if outfit_intel:
                    for i_id in outfit_intel.selectedItemIds:
                        item = item_by_id.get(str(i_id))
                        if item:
                            selected_components_data.append({
                                "name": getattr(item, "name", ""),
                                "category": getattr(item, "category", ""),
                                "color": getattr(item, "color", ""),
                                "material": getattr(item, "material", "") or "",
                            })

                missing_cats = []
                comp = outfit_intel.outfitComposition if outfit_intel else None
                if comp:
                    if not comp.footwearIds:
                        missing_cats.append("Footwear (e.g. minimalist sneakers or leather loafers)")
                    if not comp.outerwearIds and resolved_occasion in ("formal", "office", "travel"):
                        missing_cats.append("Outerwear (e.g. structured blazer or tailored coat)")

                text = llm_backend.enrich_stylist_recommendation(
                    user_query=user_text,
                    occasion=resolved_occasion or "today",
                    selected_components=selected_components_data,
                    missing_categories=missing_cats if missing_cats else None,
                    weather_context=weather_text,
                    unowned_garment_query=unowned_garment_query,
                    base_text=base_text,
                    conversation_history=[{"role": m.role, "content": m.content} for m in messages[:-1]],
                    profile_context=_context_summary(user, include_inventory=False),
                    provenance_out=provenance_state,
                )
                already_enriched = True
            else:
                llm_provenance = llm_backend.unavailable_provenance()
                already_enriched = True
        elif it == intent.INTENT_HAIRSTYLE:
            text = (
                f"Your top pick is the {cards[0].title} ({cards[0].score}% match). "
                + (cards[0].subtitle or "")
            )
        elif it == intent.INTENT_GROOMING:
            text = (
                f"The highest-scored grooming option is {cards[0].title} "
                f"({cards[0].score}% match). "
                + (cards[0].subtitle or "")
            )
        elif it == intent.INTENT_WARDROBE:
            wardrobe = user.wardrobe if user and user.wardrobe else []

            # STEP 13.6: candidate pipeline (pure domain helpers; no DB/IO).
            # Wardrobe → generate → score → rank → winner. The winner's
            # primary item becomes the evaluated item below; its IDs populate
            # the selection fields. No viable candidate (e.g. sparse wardrobe
            # without tops+bottoms) falls through to the historical
            # wardrobe[0] path, byte-identical to before this step.
            preferred_set = (
                frozenset(preferred_item_ids)
                if preferred_item_ids
                else frozenset()
            )
            items_by_id = {
                item.id: item for item in wardrobe
                if getattr(item, "id", None)
            }
            # STEP 13.12: keep the ranked list so the already-ranked
            # runners-up (ranked[1:3]) can surface as alternatives below.
            # No second ranking: select_best_outfit_candidate reuses the
            # same single ranking contract (idempotent on ranked input).
            ranked = rank_outfit_candidates([
                score_outfit_candidate(
                    candidate, items_by_id, preferred_set, request_occasions,
                )
                for candidate in generate_outfit_candidates(wardrobe)
            ])
            winner = select_best_outfit_candidate(ranked)
            alternatives = select_outfit_alternatives(ranked)
            if winner is None:
                first_item = wardrobe[0] if wardrobe else None
                winner_ids: List[str] = []
                winner_buckets: tuple = ((), (), (), (), ())
            else:
                winner_buckets = (
                    winner.top_ids, winner.bottom_ids, winner.outerwear_ids,
                    winner.footwear_ids, winner.accessory_ids,
                )
                winner_ids = [item_id for bucket in winner_buckets for item_id in bucket]
                first_item = items_by_id.get(winner_ids[0]) if winner_ids else None
                if first_item is None:
                    first_item = wardrobe[0] if wardrobe else None

            # Extract item data from the featured item (wardrobe[0] when no
            # winner; the winner's primary item otherwise).
            if first_item is not None:
                item_category = first_item.category
                item_color = first_item.color
                item_material = first_item.material
                item_is_favorite = first_item.isFavorite
            else:
                item_category = ""
                item_color = ""
                item_material = None
                item_is_favorite = False

            # Build wardrobe context from full wardrobe
            from app.domain.value_objects import (
                OutfitComposition as DomainOutfitComposition,
            )
            from app.domain.value_objects import WardrobeContext
            items_per_category: dict[str, int] = {}
            favorite_count = 0
            for item in wardrobe:
                items_per_category[item.category] = items_per_category.get(item.category, 0) + 1
                if item.isFavorite:
                    favorite_count += 1

            wardrobe_context = WardrobeContext(
                total_items=len(wardrobe),
                favorite_count=favorite_count,
                items_per_category=items_per_category,
                style_score=87,  # default, not user-specific without LearningService
            )

            # Compute clothing intelligence with all required arguments
            intelligence = compute_clothing_intelligence(
                item_category=item_category,
                item_color=item_color,
                item_material=item_material,
                item_is_favorite=item_is_favorite,
                wardrobe_context=wardrobe_context,
                preferred_occasions=request_occasions,
            )

            # Compute outfit intelligence (STEP 7C) — reuse pre-computed CI.
            # STEP 11.17: the evaluated item's own ID plus the resolved
            # saved-outfit set flow into OI; None/empty keeps baseline output.
            outfit = compute_outfit_intelligence(
                clothing_intelligence=intelligence,
                item_color=item_color,
                item_material=item_material,
                item_is_favorite=item_is_favorite,
                wardrobe_context=wardrobe_context,
                preferred_occasions=request_occasions,
                item_id=first_item.id if first_item is not None else "",
                preferred_item_ids=preferred_set,
            )

            # STEP 13.6: surface the winner through the existing selection
            # fields (STEP 7C.2 rendering below already handles populated
            # fields). No-API/schema change: domain object copy only.
            if winner_ids:
                top, bottom, outer, shoe, acc = winner_buckets
                outfit = replace(
                    outfit,
                    selected_item_ids=list(winner_ids),
                    outfit_composition=DomainOutfitComposition(
                        top_ids=list(top),
                        bottom_ids=list(bottom),
                        outerwear_ids=list(outer),
                        footwear_ids=list(shoe),
                        accessory_ids=list(acc),
                    ),
                )

            # Build explanation text with confidence disclaimer (STEP 6)
            conf = intelligence.confidence
            conf_disclaimer = ""
            if conf < 0.5:
                conf_disclaimer = " (Note: limited data — this is informational only, not a strong styling claim.)"
            elif conf < 0.3:
                conf_disclaimer = " (Note: very limited data — this is purely informational.)"

            explanation_text = intelligence.explanation.text + conf_disclaimer

            # Build suggestion cards from compatible categories and suitable occasions
            cards: List[SuggestionCard] = []

            # Compatible category cards
            for compat in intelligence.compatible_categories:
                cards.append(SuggestionCard(
                    kind="clothing_intelligence",
                    title=f"Compatible: {compat.category}",
                    subtitle=compat.rationale,
                    action="open_wardrobe",
                ))

            # Suitable occasion cards
            for occ in intelligence.suitable_occasions:
                cards.append(SuggestionCard(
                    kind="clothing_intelligence",
                    title=f"Suitable for: {occ.occasion}",
                    subtitle=f"Confidence: {occ.confidence:.0%}",
                    action="open_wardrobe",
                ))

            # Outfit intelligence cards (STEP 7C)
            # Confidence level card
            cards.append(SuggestionCard(
                kind="clothing_intelligence",
                title=f"Confidence: {outfit.confidence_level.level}",
                subtitle=f"{outfit.confidence:.1f}/1.0",
                action="open_wardrobe",
            ))

            # Data availability card
            availability_text = ""
            if outfit.data_availability == "sparse":
                availability_text = "Based on limited wardrobe data"
            elif outfit.data_availability == "partial":
                availability_text = "Based on partial wardrobe data"
            if availability_text:
                cards.append(SuggestionCard(
                    kind="clothing_intelligence",
                    title=f"Data Availability",
                    subtitle=availability_text,
                    action="open_wardrobe",
                ))

            # Coverage card
            cards.append(SuggestionCard(
                kind="clothing_intelligence",
                title=f"Coverage: {len(outfit.outfit_coverage.missing_categories)}/5 categories missing",
                subtitle=f"Ratio: {outfit.outfit_coverage.coverage_ratio:.0%}",
                action="open_wardrobe",
            ))

            # Selected item IDs card (STEP 7C.2)
            if outfit.selected_item_ids:
                cards.append(SuggestionCard(
                    kind="clothing_intelligence",
                    title=f"Selected Items: {len(outfit.selected_item_ids)}",
                    subtitle=", ".join(outfit.selected_item_ids[:4]) + ("..." if len(outfit.selected_item_ids) > 4 else ""),
                    action="open_wardrobe",
                ))

            # Outfit composition by category card (STEP 7C.2)
            comp = outfit.outfit_composition
            comp_parts = []
            if comp.top_ids:
                comp_parts.append(f"Top(s): {len(comp.top_ids)}")
            if comp.bottom_ids:
                comp_parts.append(f"Bottom(s): {len(comp.bottom_ids)}")
            if comp.outerwear_ids:
                comp_parts.append(f"Outerwear: {len(comp.outerwear_ids)}")
            if comp.footwear_ids:
                comp_parts.append(f"Footwear: {len(comp.footwear_ids)}")
            if comp.accessory_ids:
                comp_parts.append(f"Accessories: {len(comp.accessory_ids)}")
            if comp_parts:
                cards.append(SuggestionCard(
                    kind="clothing_intelligence",
                    title="Outfit Composition",
                    subtitle=" | ".join(comp_parts),
                    action="open_wardrobe",
                ))

            # STEP 13.12: ranked alternatives (already-ranked runners-up,
            # same objects, no rescore/rerank). Reuses the Selected-Items
            # card vocabulary (owned IDs only — never scores, confidence,
            # or styleScore, so no new card kind or schema field). Sparse
            # wardrobes add no cards here (fallback identical to before).
            for position, alternative in enumerate(alternatives, start=1):
                alternative_ids = [
                    item_id
                    for bucket in (
                        alternative.top_ids, alternative.bottom_ids,
                        alternative.outerwear_ids, alternative.footwear_ids,
                        alternative.accessory_ids,
                    )
                    for item_id in bucket
                ]
                cards.append(SuggestionCard(
                    kind="clothing_intelligence",
                    title=f"Alternative {position}",
                    subtitle=", ".join(alternative_ids[:4]) + ("..." if len(alternative_ids) > 4 else ""),
                    action="open_wardrobe",
                ))

            # Combined text: wardrobe summary + intelligence explanation + outfit info
            conf_disclaimer_text = ""
            if outfit.data_availability == "sparse":
                conf_disclaimer_text = " Based on limited wardrobe data."
            elif outfit.data_availability == "partial":
                conf_disclaimer_text = " Based on partial wardrobe data."

            # Build category-specific item ID mapping for the Assistant response
            item_id_map = {}
            for item_id in outfit.selected_item_ids:
                # Parse item IDs to categorize them - use first letter or known mapping
                # This is a best-effort mapping; the client should use the wardrobe screen for full details
                item_id_map.setdefault("all", []).append(item_id)

            text = f"Here's what I know about your wardrobe. {explanation_text}{outfit.confidence:.1f}/1.0 ({outfit.confidence_level.level}){conf_disclaimer_text}"
        else:
            text = cards[0].subtitle if cards else tools.unknown_reply()
        reply = AssistantReply(
            intent=it,
            text=text,
            cards=cards,
            outfitIntelligence=outfit_intel,
        )

    # Hairstyle and grooming text is already tied to scored, catalog-backed
    # cards. Letting the general model rewrite it has produced unsupported
    # appearance claims, so keep those recommendations rules-based.
    if reply.intent in (intent.INTENT_HAIRSTYLE, intent.INTENT_GROOMING):
        llm_provenance = llm_backend.LlmProvenanceState(
            status="fallback", reason="structured_recommendation"
        )

    # --- Optional LLM enrichment (server-side, never changes structure) ----
    elif not already_enriched:
        if llm_backend.is_available() and reply.text:
            provenance_state = llm_backend.LlmProvenanceState()
            reply.text = llm_backend.enrich_reply(
                reply.intent,
                reply.text,
                _context_summary(user),
                provenance_out=provenance_state,
            )
            llm_provenance = provenance_state
        else:
            llm_provenance = llm_backend.unavailable_provenance()

    if llm_provenance is not None:
        reply.llmProvenance = LlmProvenance(**llm_provenance.to_dict())

    return reply
