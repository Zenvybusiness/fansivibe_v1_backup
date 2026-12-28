"""AS04-B — Reusable Adaptive Decision-Support Mechanisms.

Extracted strictly from the mechanisms demonstrated by AS04-A without
duplicating domain-owned recommendation engines (`GenerateOutfit`,
`recommend_hairstyle`, `recommend_grooming`).

Provides:
- Authorized profile/exclusion/budget reading (known vs unknown vs cleared)
- Currency-aware budget representation (never guessing currency or item prices)
- Hard material/color exclusion filtering
- Bounded single-question missing-info gate with skip support
- Evidence summary builder separating verified facts from provisional guidance
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Iterable, Optional, Sequence

from app.ai import tools
from app.infrastructure.external.ephemeral_repositories import (
    EphemeralWardrobeItemRepository,
)
from app.models.schemas import (
    AssistantReply,
    ClarificationOption,
    SuggestionCard,
    UserContext,
    WardrobeItem,
)

_BUDGET_OVERRIDE_RE = re.compile(
    r"\b(?:budget|under|max|limit)\s*(?:of\s*)?(?:(\$|usd|inr|eur|gbp|₹|€|£)\s*)?(\d+(?:\.\d+)?)\s*(usd|inr|eur|gbp)?\b",
    re.IGNORECASE,
)

_EXCLUDE_MATERIAL_RE = re.compile(
    r"\b(?:no|avoid|exclude|without)\s+(polyester|wool|leather|silk|linen|denim|synthetic|nylon|cotton)\b",
    re.IGNORECASE,
)

_UNSUPPORTED_CONSTRAINT_PATTERNS = (
    (re.compile(r"\b\d+(?:\.\d+)?\s*(?:inch|inches|cm|mm)\b", re.IGNORECASE), "exact garment measurements"),
    (re.compile(r"\b(?:vegan[- ]certified|organic[- ]certified|fair[- ]trade|hypoallergenic)\b", re.IGNORECASE), "material/dye certifications"),
    (re.compile(r"\b(?:under\s+\d+\s*(?:grams|gsm)|thread\s+count)\b", re.IGNORECASE), "fabric weight or thread count"),
)

_CURRENCY_SYMBOL_MAP = {
    "$": "USD",
    "usd": "USD",
    "₹": "INR",
    "inr": "INR",
    "€": "EUR",
    "eur": "EUR",
    "£": "GBP",
    "gbp": "GBP",
}


@dataclass(frozen=True)
class BudgetConstraint:
    amount: float
    currency: Optional[str]  # None => currency unknown
    source: str  # "profile" | "task_local"

    def format_label(self) -> str:
        cur = self.currency if self.currency else "currency unknown"
        return f"{self.amount:g} ({cur})"


@dataclass(frozen=True)
class AuthorizedProfileView:
    """Authorized known/unknown/cleared view of a UserContext."""

    face_evidence: tuple[str, ...]
    excluded_materials: tuple[str, ...]
    disliked_colors: tuple[str, ...]
    excluded_colors: tuple[str, ...]
    excluded_wardrobe_item_ids: tuple[str, ...]
    budget: Optional[BudgetConstraint]


def read_authorized_profile(user: Optional[UserContext]) -> AuthorizedProfileView:
    """Extract only explicitly present authorized attributes (never infer cleared/missing)."""
    face_ev: list[str] = []
    face = user.face if user else None
    if face:
        if face.faceShape:
            face_ev.append(f"face shape: {face.faceShape}")
        if face.hairType:
            face_ev.append(f"hair type: {face.hairType}")
        if face.hairDensity:
            face_ev.append(f"hair density: {face.hairDensity}")
        if face.skinTone:
            face_ev.append(f"skin tone: {face.skinTone}")

    prefs = user.profilePreferences if user else None
    owner = getattr(user, "_owner_context", None) if user else None

    excluded_materials = tuple(
        m.strip().lower()
        for m in ((prefs.excludedMaterials or []) if prefs else [])
        if isinstance(m, str) and m.strip()
    )
    disliked_colors = tuple(
        c.strip().lower()
        for c in ((prefs.dislikedColors or []) if prefs else [])
        if isinstance(c, str) and c.strip()
    )
    excluded_colors = tuple(
        c.strip().lower()
        for c in ((prefs.excludedColors or []) if prefs else [])
        if isinstance(c, str) and c.strip()
    )
    excluded_wardrobe_item_ids = tuple(
        str(item_id) for item_id in ((prefs.excludedWardrobeItemIds or []) if prefs else [])
        if isinstance(item_id, str) and item_id.strip()
    )

    budget: Optional[BudgetConstraint] = None
    if owner is not None and owner.max_budget is not None:
        budget = BudgetConstraint(
            amount=float(owner.max_budget),
            currency=owner.budget_currency or None,
            source="profile",
        )
    elif prefs is not None and prefs.maxBudget is not None:
        budget = BudgetConstraint(
            amount=float(prefs.maxBudget),
            currency=None,
            source="profile",
        )

    return AuthorizedProfileView(
        face_evidence=tuple(face_ev),
        excluded_materials=excluded_materials,
        disliked_colors=disliked_colors,
        excluded_colors=excluded_colors,
        excluded_wardrobe_item_ids=excluded_wardrobe_item_ids,
        budget=budget,
    )


def parse_task_local_budget(text: str) -> Optional[BudgetConstraint]:
    """Parse an explicit budget override from a user message, preserving currency."""
    match = _BUDGET_OVERRIDE_RE.search(text or "")
    if not match:
        return None
    sym_before, raw_amount, sym_after = match.groups()
    raw_cur = (sym_before or sym_after or "").strip().lower()
    currency = _CURRENCY_SYMBOL_MAP.get(raw_cur) if raw_cur else None
    return BudgetConstraint(
        amount=float(raw_amount),
        currency=currency,
        source="task_local",
    )


def parse_task_local_material_exclusions(text: str) -> tuple[str, ...]:
    """Parse explicit material exclusions (e.g. 'no polyester') from a turn."""
    return tuple(m.lower() for m in _EXCLUDE_MATERIAL_RE.findall(text or ""))


def filter_excluded_wardrobe(
    wardrobe: Sequence[WardrobeItem],
    *,
    excluded_materials: Iterable[str] = (),
    excluded_colors: Iterable[str] = (),
    excluded_item_ids: Iterable[str] = (),
    disliked_colors: Iterable[str] = (),
) -> list[WardrobeItem]:
    """Enforce explicit hard material/color exclusions; dislikes stay advisory."""
    mat_set = {m.strip().lower() for m in excluded_materials if m and m.strip()}
    col_set = {c.strip().lower() for c in excluded_colors if c and c.strip()}
    id_set = {str(item_id) for item_id in excluded_item_ids if item_id}
    if not mat_set and not col_set and not id_set:
        return list(wardrobe)
    kept: list[WardrobeItem] = []
    for item in wardrobe:
        mat = (item.material or "").strip().lower()
        col = (item.color or "").strip().lower()
        if str(item.id) in id_set:
            continue
        if mat and any(ex in mat for ex in mat_set):
            continue
        if col and any(dc in col for dc in col_set):
            continue
        kept.append(item)
    return kept


def select_single_missing_question(
    *,
    question_text: str,
    options: Sequence[ClarificationOption],
    intent: str = "outfit",
    include_skip: bool = True,
) -> AssistantReply:
    """Build a bounded single-question clarification reply with optional skip."""
    chips = list(options)
    if include_skip and not any(c.value == "skip" for c in chips):
        chips.append(ClarificationOption(label="Skip & recommend now", value="skip"))
    return AssistantReply(
        intent=intent,
        text=question_text,
        clarifications=chips,
    )


def format_constraint_notes(
    *,
    excluded_materials: Sequence[str],
    excluded_colors: Sequence[str] = (),
    excluded_item_ids: Sequence[str] = (),
    disliked_colors: Sequence[str],
    budget: Optional[BudgetConstraint],
    has_owned_items: bool,
) -> list[str]:
    """Format honest constraint notes without inventing currency or item prices."""
    notes: list[str] = []
    if excluded_materials:
        notes.append("excluding " + ", ".join(dict.fromkeys(excluded_materials)))
    if disliked_colors:
        notes.append("avoiding " + ", ".join(dict.fromkeys(disliked_colors)))
    if budget is not None:
        if has_owned_items:
            notes.append(
                f"owned wardrobe items require no new spend; any additions bounded by {budget.format_label()}"
            )
        else:
            notes.append(f"shopping guidance within {budget.format_label()}")
    return notes


def detect_unsupported_constraints(text: str) -> list[str]:
    """Identify specific constraints the system cannot verify or enforce."""
    found: list[str] = []
    for pattern, label in _UNSUPPORTED_CONSTRAINT_PATTERNS:
        if pattern.search(text or "") and label not in found:
            found.append(label)
    return found


def apply_wardrobe_exclusions(
    user: Optional[UserContext],
    *,
    excluded_materials: Sequence[str],
    disliked_colors: Sequence[str],
    wardrobe_items: Optional[object],
    generate_outfit: Optional[object],
    user_id: Optional[object],
    excluded_colors: Sequence[str] = (),
    excluded_item_ids: Sequence[str] = (),
) -> tuple[Optional[UserContext], Optional[object], Optional[object], Optional[object]]:
    """Apply explicit hard exclusions without mutating caller state."""
    if user is None or (not excluded_materials and not excluded_colors and not excluded_item_ids):
        return user, wardrobe_items, generate_outfit, user_id
    filtered = filter_excluded_wardrobe(
        user.wardrobe,
        excluded_materials=excluded_materials,
        excluded_colors=excluded_colors,
        excluded_item_ids=excluded_item_ids,
        disliked_colors=disliked_colors,
    )
    if len(filtered) == len(user.wardrobe):
        return user, wardrobe_items, generate_outfit, user_id
    return (
        user.model_copy(update={"wardrobe": filtered}),
        EphemeralWardrobeItemRepository(filtered),
        None,
        None,
    )


def build_grooming_and_hair_card(
    user: Optional[UserContext],
    auth_profile: AuthorizedProfileView,
    *,
    occasion_label: str,
) -> tuple[SuggestionCard, Optional[str]]:
    """Build an evidence-gated hair/grooming card without inventing attributes."""
    if auth_profile.face_evidence:
        hair_cards = tools.recommend_hairstyle(user)
        if hair_cards:
            top_hair = hair_cards[0]
            return (
                SuggestionCard(
                    kind="hairstyle",
                    title=f"{occasion_label} Hair: {top_hair.title}",
                    subtitle=f"Grounded in your profile ({', '.join(auth_profile.face_evidence)})",
                    items=top_hair.items,
                    action="open_hairstyle",
                ),
                f"grooming/hair aligned with your profile ({', '.join(auth_profile.face_evidence)})",
            )
    return (
        SuggestionCard(
            kind="grooming",
            title="Grooming & Hair Basics",
            subtitle="No face or hair profile on file — universal tidy prep only (open studios for personalized advice)",
            items=[
                "Keep hair neat and styled cleanly",
                "Tidy facial hair edges or clean shave",
                "Open Hairstyle or Grooming Studio for personalized recommendations",
            ],
            action="open_grooming",
        ),
        None,
    )
