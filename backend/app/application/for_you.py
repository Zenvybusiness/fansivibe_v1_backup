"""For You Personalization application use case for Fansivibe Discovery (DISCOVERY-04).

Orchestrates candidate retrieval, privacy-safe user context resolution,
hard eligibility filtering, deterministic relevance ranking, and bounded pagination.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import Any, Mapping, Optional, Sequence, Union
from uuid import UUID

from app.application.candidate_retrieval import RetrieveProductCandidates
from app.domain.ports.repositories import (
    ProductFilterCriteria,
    UserStateRepository,
    WardrobeItemRepository,
)
from app.domain.services.candidate_filters import (
    validate_criteria,
    validate_pagination,
)
from app.domain.learning_controls import LearningControls
from app.domain.style_preferences import ExplicitStylePreferences
from app.domain.services.personalization import (
    CANONICAL_PREFERENCE_KEYS,
    PREFERENCE_KEY_ALIASES,
    PersonalizationPreferences,
    RankedCandidate,
    UserPersonalizationContext,
    WardrobeAffinityContext,
    build_wardrobe_affinity_context,
    filter_excluded_candidates,
    normalize_preferences,
    rank_personalized_candidates,
)


@dataclass(frozen=True)
class ForYouPersonalizationResult:
    """Paginated result of For You personalized product recommendations."""

    items: tuple[RankedCandidate, ...]
    total_count: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_prev: bool
    applied_context: UserPersonalizationContext
    is_personalized: bool = False
    applied_criteria: ProductFilterCriteria = field(
        default_factory=ProductFilterCriteria
    )


class PersonalizeForYou:
    """Application use case for retrieving and ranking personalized product candidates.

    Invariants:
    - Hard eligibility filters are applied before scoring.
    - Unauthenticated/guest contexts (user_id=None or is_guest=True) CANNOT access another user's profile/wardrobe.
    - Missing preferences remain neutral; unknown data is neither penalized nor rewarded.
    - Deterministic tie-breaking across equal scores.
    """

    def __init__(
        self,
        candidate_retrieval: RetrieveProductCandidates,
        user_state_repo: Optional[UserStateRepository] = None,
        wardrobe_repo: Optional[WardrobeItemRepository] = None,
    ) -> None:
        self._retrieval = candidate_retrieval
        self._user_state_repo = user_state_repo
        self._wardrobe_repo = wardrobe_repo

    def _resolve_context(
        self,
        user_id: Optional[UUID],
        is_guest: bool,
        explicit_prefs: Optional[PersonalizationPreferences],
        explicit_style: Optional[ExplicitStylePreferences] = None,
        override_disliked_aesthetics: Optional[Sequence[str]] = None,
    ) -> UserPersonalizationContext:
        """Resolve verified user context or construct an unauthenticated guest context."""
        request_overrides = tuple(dict.fromkeys(
            a.strip().lower()
            for a in (override_disliked_aesthetics or ())
            if isinstance(a, str) and a.strip()
        ))
        # Privacy guard: guest or unauthenticated contexts must never query user repositories
        if user_id is None or is_guest:
            base_prefs = explicit_prefs or PersonalizationPreferences()
            return UserPersonalizationContext(
                user_id=None,
                is_guest=True,
                display_name=None,
                style_profile={},
                preferences=replace(
                    base_prefs,
                    override_disliked_aesthetics=request_overrides,
                ),
                wardrobe_context=WardrobeAffinityContext(has_wardrobe=False),
            )

        # Authenticated context: read owner-scoped data only
        profile_style: dict = {}
        stored_prefs: dict = {}
        display_name: Optional[str] = None

        if self._user_state_repo is not None:
            profile = self._user_state_repo.get_profile(user_id=user_id)
            if profile is not None:
                display_name = profile.display_name
                profile_style = dict(profile.style_profile or {})
                stored_prefs = dict(profile.preferences or {})

        from app.domain.privacy_controls import PrivacyControls
        use_persisted = PrivacyControls.from_preferences(stored_prefs).allows_shared_context
        if not use_persisted:
            profile_style = {}
            stored_prefs = {}

        # Normalize stored preferences from database JSONB
        stored = normalize_preferences(stored_prefs)

        # Merge with explicit preferences (explicit takes precedence where provided)
        merged_categories = (
            explicit_prefs.preferred_categories
            if (explicit_prefs and explicit_prefs.preferred_categories)
            else stored.preferred_categories
        )
        merged_excluded_cats = tuple(dict.fromkeys(
            (*stored.excluded_categories, *(explicit_prefs.excluded_categories if explicit_prefs else ()))
        ))
        merged_brands = (
            explicit_prefs.preferred_brands
            if (explicit_prefs and explicit_prefs.preferred_brands)
            else stored.preferred_brands
        )
        merged_excluded_brands = (
            explicit_prefs.excluded_brands
            if (explicit_prefs and explicit_prefs.excluded_brands)
            else stored.excluded_brands
        )
        merged_occasions = (
            explicit_prefs.preferred_occasions
            if (explicit_prefs and explicit_prefs.preferred_occasions)
            else stored.preferred_occasions
        )
        merged_colors = (
            explicit_style.preferred_colors
            if (explicit_style is not None and explicit_style.preferred_colors is not None)
            else (
                explicit_prefs.preferred_colors
                if (explicit_prefs and explicit_prefs.preferred_colors)
                else stored.preferred_colors
            )
        )
        merged_disliked_colors = (
            explicit_style.disliked_colors
            if (explicit_style is not None and explicit_style.disliked_colors is not None)
            else (
                explicit_prefs.disliked_colors
                if (explicit_prefs and explicit_prefs.disliked_colors)
                else stored.disliked_colors
            )
        )
        merged_excluded_colors = (
            explicit_style.excluded_colors
            if explicit_style is not None and explicit_style.excluded_colors is not None
            else (explicit_prefs.excluded_colors if explicit_prefs else ())
        )
        merged_excluded_wardrobe_ids = tuple(dict.fromkeys((
            *stored.excluded_wardrobe_item_ids,
            *(explicit_prefs.excluded_wardrobe_item_ids if explicit_prefs else ()),
        )))
        merged_excluded_catalog_ids = tuple(dict.fromkeys((
            *stored.excluded_catalog_item_ids,
            *(explicit_prefs.excluded_catalog_item_ids if explicit_prefs else ()),
        )))
        merged_materials = (
            explicit_style.preferred_materials
            if (explicit_style is not None and explicit_style.preferred_materials is not None)
            else (
                explicit_prefs.preferred_materials
                if (explicit_prefs and explicit_prefs.preferred_materials)
                else stored.preferred_materials
            )
        )
        merged_excluded_materials = (
            explicit_style.excluded_materials
            if (explicit_style is not None and explicit_style.excluded_materials is not None)
            else (
                explicit_prefs.excluded_materials
                if (explicit_prefs and explicit_prefs.excluded_materials)
                else stored.excluded_materials
            )
        )
        merged_fits = (
            explicit_prefs.preferred_fits
            if (explicit_prefs and explicit_prefs.preferred_fits)
            else stored.preferred_fits
        )
        merged_silhouettes = (
            explicit_prefs.preferred_silhouettes
            if (explicit_prefs and explicit_prefs.preferred_silhouettes)
            else stored.preferred_silhouettes
        )
        merged_aesthetics = (
            explicit_style.preferred_aesthetics
            if (explicit_style is not None and explicit_style.preferred_aesthetics is not None)
            else (
                explicit_prefs.preferred_aesthetics
                if (explicit_prefs and explicit_prefs.preferred_aesthetics)
                else stored.preferred_aesthetics
            )
        )
        merged_disliked_aesthetics = (
            explicit_style.disliked_aesthetics
            if (explicit_style is not None and explicit_style.disliked_aesthetics is not None)
            else (
                explicit_prefs.disliked_aesthetics
                if (explicit_prefs and explicit_prefs.disliked_aesthetics)
                else stored.disliked_aesthetics
            )
        )
        merged_never_recommend_aesthetics = (
            explicit_style.never_recommend_aesthetics
            if (explicit_style is not None and explicit_style.never_recommend_aesthetics is not None)
            else tuple(dict.fromkeys((
                *stored.never_recommend_aesthetics,
                *(explicit_prefs.never_recommend_aesthetics if explicit_prefs else ()),
            )))
        )
        merged_max_price = (
            explicit_prefs.max_price
            if (explicit_prefs and explicit_prefs.max_price is not None)
            else stored.max_price
        )
        merged_min_price = (
            explicit_prefs.min_price
            if (explicit_prefs and explicit_prefs.min_price is not None)
            else stored.min_price
        )
        merged_currency = (
            explicit_prefs.currency
            if (explicit_prefs and explicit_prefs.currency is not None)
            else stored.currency
        )

        effective_prefs = PersonalizationPreferences(
            preferred_categories=merged_categories,
            excluded_categories=merged_excluded_cats,
            preferred_brands=merged_brands,
            excluded_brands=merged_excluded_brands,
            preferred_colors=merged_colors,
            disliked_colors=merged_disliked_colors,
            excluded_colors=merged_excluded_colors,
            excluded_wardrobe_item_ids=merged_excluded_wardrobe_ids,
            excluded_catalog_item_ids=merged_excluded_catalog_ids,
            preferred_materials=merged_materials,
            excluded_materials=merged_excluded_materials,
            preferred_fits=merged_fits,
            preferred_silhouettes=merged_silhouettes,
            preferred_occasions=merged_occasions,
            preferred_aesthetics=merged_aesthetics,
            disliked_aesthetics=merged_disliked_aesthetics,
            never_recommend_aesthetics=merged_never_recommend_aesthetics,
            override_disliked_aesthetics=request_overrides,
            max_price=merged_max_price,
            min_price=merged_min_price,
            currency=merged_currency,
        )

        # Read owner-scoped wardrobe items with bounded pagination (P0-3 / K9 pattern)
        wardrobe_affinity = WardrobeAffinityContext(has_wardrobe=False)
        if self._wardrobe_repo is not None and use_persisted:
            items: list = []
            seen_ids: set = set()
            w_page = 1
            while w_page <= 100:
                batch, total = self._wardrobe_repo.get_for_user(
                    user_id=user_id, page=w_page, page_size=100
                )
                for rec in batch:
                    rid = getattr(rec, "id", None)
                    if str(rid) in set(merged_excluded_wardrobe_ids):
                        continue
                    if rid not in seen_ids:
                        seen_ids.add(rid)
                        items.append(rec)
                if len(items) >= int(total or 0) or not batch:
                    break
                w_page += 1
            wardrobe_affinity = build_wardrobe_affinity_context(
                items, include_inferred=LearningControls.from_preferences(stored_prefs).allows_undated,
            )

        return UserPersonalizationContext(
            user_id=user_id,
            is_guest=False,
            display_name=display_name,
            style_profile=profile_style,
            preferences=effective_prefs,
            wardrobe_context=wardrobe_affinity,
        )

    def __call__(
        self,
        user_id: Optional[UUID] = None,
        criteria: Optional[ProductFilterCriteria] = None,
        preferences: Optional[Union[PersonalizationPreferences, Mapping[str, Any]]] = None,
        *,
        page: int = 1,
        page_size: int = 20,
        is_guest: bool = False,
        default_currency: Optional[str] = None,
        override_disliked_aesthetics: Optional[Sequence[str]] = None,
        temporary_excluded_catalog_item_ids: Optional[Sequence[str]] = None,
    ) -> ForYouPersonalizationResult:
        validate_pagination(page, page_size)

        explicit_style = (
            ExplicitStylePreferences.from_preferences(preferences)
            if isinstance(preferences, Mapping)
            else None
        )
        explicit_prefs = (
            normalize_preferences(preferences)
            if isinstance(preferences, Mapping)
            else preferences
        )

        # 1. Resolve user personalization context
        context = self._resolve_context(
            user_id,
            is_guest,
            explicit_prefs,
            explicit_style=explicit_style,
            override_disliked_aesthetics=override_disliked_aesthetics,
        )
        if temporary_excluded_catalog_item_ids:
            context = replace(context, preferences=replace(
                context.preferences,
                excluded_catalog_item_ids=tuple(dict.fromkeys((
                    *context.preferences.excluded_catalog_item_ids,
                    *(str(value) for value in temporary_excluded_catalog_item_ids),
                ))),
            ))

        # 2. Build effective hard criteria merging criteria with hard user exclusions / budget limits
        user_prefs = context.preferences
        requested = criteria or ProductFilterCriteria()
        validate_criteria(requested)
        request_exclusions = tuple(c.strip().lower() for c in requested.exclude_categories or ())
        effective_exclude_categories = tuple(dict.fromkeys(
            (*request_exclusions, *user_prefs.excluded_categories)
        ))
        effective_categories = tuple(
            c for c in requested.categories or ()
            if c.strip().lower() not in effective_exclude_categories
        )
        categories_conflict = bool(requested.categories and not effective_categories)

        effective_exclude_brands = requested.exclude_brands or user_prefs.excluded_brands
        minimums = [price for price in (requested.min_price, user_prefs.min_price) if price is not None]
        maximums = [price for price in (requested.max_price, user_prefs.max_price) if price is not None]
        effective_min_price = max(minimums, default=None)
        effective_max_price = min(maximums, default=None)
        saved_price_filter = user_prefs.min_price is not None or user_prefs.max_price is not None
        saved_price_currency = (user_prefs.currency or "INR").strip().upper()
        effective_currency = requested.currency or user_prefs.currency or default_currency
        if effective_currency is None and (minimums or maximums):
            effective_currency = "INR"
        currency_conflict = bool(
            saved_price_filter and effective_currency
            and effective_currency.strip().upper() != saved_price_currency
        )
        price_conflict = bool(minimums and maximums and max(minimums) > min(maximums))
        has_saved_constraints = (
            set(effective_exclude_categories) != set(request_exclusions)
            or bool(user_prefs.excluded_brands and not requested.exclude_brands)
            or bool(user_prefs.never_recommend_aesthetics)
            or effective_min_price != requested.min_price
            or effective_max_price != requested.max_price
            or bool(user_prefs.currency and not requested.currency and user_prefs.currency != default_currency)
        )

        hard_criteria = replace(
            requested,
            categories=effective_categories or None,
            exclude_categories=effective_exclude_categories or None,
            exclude_brands=effective_exclude_brands or None,
            min_price=effective_min_price,
            max_price=effective_max_price,
            currency=effective_currency,
        )
        # Conflicting saved and request filters describe an empty result.
        items_accum: list = []
        if not (categories_conflict or currency_conflict or price_conflict):
            first_page = self._retrieval(
                criteria=hard_criteria, sort_order="newest", page=1, page_size=100,
            )
            items_accum.extend(first_page.items)
            for next_page in range(2, min(first_page.total_pages, 5) + 1):
                result = self._retrieval(
                    criteria=hard_criteria, sort_order="newest", page=next_page, page_size=100,
                )
                items_accum.extend(result.items)

        # 4. Enforce permanent aesthetic exclusions BEFORE ranking, then rank deterministically
        candidate_pairs = filter_excluded_candidates(
            [(c.product, c.ffo_bridge) for c in items_accum],
            context.preferences.never_recommend_aesthetics,
        )
        ranked_items = rank_personalized_candidates(candidate_pairs, context)

        # 5. Apply bounded pagination over ranked candidates
        total_count = len(ranked_items)
        total_pages = (total_count + page_size - 1) // page_size if total_count > 0 else 0
        offset = (page - 1) * page_size
        items_slice = tuple(ranked_items[offset : offset + page_size])

        has_next = (page * page_size) < total_count
        has_prev = page > 1 and total_count > 0

        return ForYouPersonalizationResult(
            items=items_slice,
            total_count=total_count,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            has_next=has_next,
            has_prev=has_prev,
            applied_context=context,
            is_personalized=not context.is_guest and (
                has_saved_constraints or any(
                    item.breakdown.preference_match
                    or item.breakdown.style_profile_match
                    or item.breakdown.wardrobe_complementarity
                    for item in ranked_items
                )
            ),
            applied_criteria=hard_criteria,
        )
