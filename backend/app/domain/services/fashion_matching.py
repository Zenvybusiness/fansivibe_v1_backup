"""Conservative fashion-specific normalization and matching pipeline (BHI-04 / WP-01).

Pure Python, zero external LLM/network calls. Uses RapidFuzz automatically when
installed, with a deterministic stdlib fallback (token-set + SequenceMatcher).

Key safety invariant:
- Never auto-merges products based solely on fuzzy title similarity or visual resemblance.
- Preserves original values alongside normalized values.
- Different article IDs, GTINs, colors, materials, pack sizes, or sizes raise explicit conflicts.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from difflib import SequenceMatcher
import re
from typing import Optional

try:
    from rapidfuzz.fuzz import token_set_ratio as _rf_token_set_ratio  # type: ignore
except ImportError:  # pragma: no cover - stdlib fallback active when rapidfuzz absent
    _rf_token_set_ratio = None

EXACT_MATCH = "EXACT_MATCH"
POSSIBLE_MATCH = "POSSIBLE_MATCH"
SIMILAR_PRODUCT = "SIMILAR_PRODUCT"
NO_MATCH = "NO_MATCH"
CONFLICT = "CONFLICT"

_BRAND_ALIASES: dict[str, str] = {
    "hm": "h&m",
    "h and m": "h&m",
    "hennes & mauritz": "h&m",
    "levis": "levi's",
    "levi strauss": "levi's",
    "levi strauss & co": "levi's",
    "uspa": "u.s. polo assn.",
    "us polo": "u.s. polo assn.",
    "us polo assn": "u.s. polo assn.",
    "u s polo assn": "u.s. polo assn.",
    "m&s": "marks & spencer",
    "marks and spencer": "marks & spencer",
    "tommy": "tommy hilfiger",
    "ck": "calvin klein",
    "lp": "louis philippe",
    "vh": "van heusen",
}

_MATERIAL_MAP: dict[str, str] = {
    "100% cotton": "cotton",
    "pure cotton": "cotton",
    "organic cotton": "cotton",
    "oxford cotton": "cotton",
    "poly cotton": "cotton-blend",
    "poly-cotton": "cotton-blend",
    "cotton blend": "cotton-blend",
    "100% linen": "linen",
    "pure linen": "linen",
    "100% polyester": "polyester",
    "faux leather": "synthetic-leather",
    "pu leather": "synthetic-leather",
    "genuine leather": "leather",
    "full grain leather": "leather",
}

_COLOR_MAP: dict[str, str] = {
    "off white": "off-white",
    "ivory": "off-white",
    "light blue": "light-blue",
    "sky blue": "light-blue",
    "dark blue": "navy",
    "navy blue": "navy",
    "jet black": "black",
    "charcoal grey": "charcoal",
    "charcoal gray": "charcoal",
    "grey": "gray",
}

_SIZE_MAP: dict[str, str] = {
    "extra small": "XS",
    "small": "S",
    "medium": "M",
    "large": "L",
    "extra large": "XL",
    "double xl": "XXL",
    "2xl": "XXL",
    "triple xl": "XXXL",
    "3xl": "XXXL",
}

_NOISE_WORDS = {"men", "mens", "men's", "for", "by", "new", "latest", "best", "buy", "online", "original"}
_PACK_RE = re.compile(r"\b(?:pack of|set of|combo of)\s*(\d+)\b|\b(\d+)\s*[-]?\s*pack\b", re.I)
_PUNCT_RE = re.compile(r"[^\w\s&'-]+")
_WS_RE = re.compile(r"\s+")


def _clean(value: Optional[str]) -> str:
    if not value:
        return ""
    return _WS_RE.sub(" ", value.strip())


def normalize_brand(value: Optional[str]) -> str:
    raw = _clean(value).lower()
    if not raw:
        return ""
    key = _WS_RE.sub(" ", re.sub(r"[.'']", "", raw)).strip()
    return _BRAND_ALIASES.get(raw) or _BRAND_ALIASES.get(key) or raw


def normalize_title(value: Optional[str]) -> str:
    raw = _clean(value).lower()
    if not raw:
        return ""
    cleaned = _PUNCT_RE.sub(" ", raw)
    tokens = [t for t in _WS_RE.sub(" ", cleaned).split() if t and t not in _NOISE_WORDS]
    return " ".join(tokens)


def normalize_material(value: Optional[str]) -> str:
    raw = _clean(value).lower()
    if not raw:
        return ""
    return _MATERIAL_MAP.get(raw, raw)


def normalize_color(value: Optional[str]) -> str:
    raw = _clean(value).lower()
    if not raw:
        return ""
    return _COLOR_MAP.get(raw, raw.replace(" ", "-"))


def normalize_size(value: Optional[str]) -> str:
    raw = _clean(value)
    if not raw:
        return ""
    low = raw.lower()
    if low in _SIZE_MAP:
        return _SIZE_MAP[low]
    m = re.match(r"^(uk|us|eu)\s*[-]?\s*(\d+(?:\.\d+)?)$", low)
    if m:
        return f"{m.group(1).upper()}-{m.group(2)}"
    return raw.upper()


def normalize_identifier(value: Optional[str]) -> str:
    raw = _clean(value).upper()
    return re.sub(r"[^A-Z0-9]", "", raw)


def extract_pack_size(title: Optional[str], explicit: Optional[int] = None) -> Optional[int]:
    if explicit is not None and explicit > 0:
        return int(explicit)
    if not title:
        return None
    m = _PACK_RE.search(title)
    if m:
        return int(m.group(1) or m.group(2))
    return None


def title_similarity(left: str, right: str) -> float:
    """Return 0..1 deterministic similarity score (uses RapidFuzz if installed)."""
    if not left or not right:
        return 0.0
    if _rf_token_set_ratio is not None:
        return round(float(_rf_token_set_ratio(left, right)) / 100.0, 4)
    lt = set(left.split())
    rt = set(right.split())
    if not lt or not rt:
        return 0.0
    inter = " ".join(sorted(lt & rt))
    if inter:
        s1 = SequenceMatcher(None, inter, " ".join(sorted(lt))).ratio()
        s2 = SequenceMatcher(None, inter, " ".join(sorted(rt))).ratio()
        s3 = SequenceMatcher(None, left, right).ratio()
        return round(max(s1, s2, s3) if len(lt & rt) == min(len(lt), len(rt)) else (0.5 * (len(lt & rt) / len(lt | rt)) + 0.5 * s3), 4)
    return round(SequenceMatcher(None, left, right).ratio(), 4)


@dataclass(frozen=True)
class ProductMatchInput:
    source_name: str
    source_product_id: str
    title: str
    brand: Optional[str] = None
    category: Optional[str] = None
    subcategory: Optional[str] = None
    gtin: Optional[str] = None
    article_id: Optional[str] = None
    material: Optional[str] = None
    color: Optional[str] = None
    size: Optional[str] = None
    pack_size: Optional[int] = None


@dataclass(frozen=True)
class MatchEvaluation:
    status: str  # EXACT_MATCH | POSSIBLE_MATCH | SIMILAR_PRODUCT | NO_MATCH | CONFLICT
    score: float
    auto_merge_allowed: bool
    conflict_reasons: tuple[str, ...] = ()
    evidence: dict = field(default_factory=dict)
    normalized_fields: dict = field(default_factory=dict)


def _norm_dict(p: ProductMatchInput) -> dict:
    return {
        "original_brand": p.brand,
        "brand": normalize_brand(p.brand),
        "original_title": p.title,
        "title": normalize_title(p.title),
        "category": _clean(p.category).lower(),
        "subcategory": _clean(p.subcategory).lower(),
        "gtin": normalize_identifier(p.gtin),
        "article_id": normalize_identifier(p.article_id),
        "material": normalize_material(p.material),
        "color": normalize_color(p.color),
        "size": normalize_size(p.size),
        "pack_size": extract_pack_size(p.title, p.pack_size),
    }


def classify_fashion_match(
    candidate: ProductMatchInput,
    target: ProductMatchInput,
    *,
    same_source_identity: bool = False,
) -> MatchEvaluation:
    """Conservatively classify whether candidate matches target."""
    if not candidate.source_name.strip() or not candidate.source_product_id.strip() or not candidate.title.strip():
        return MatchEvaluation(
            status=NO_MATCH,
            score=0.0,
            auto_merge_allowed=False,
            conflict_reasons=("missing_required_source_or_title",),
        )

    nc = _norm_dict(candidate)
    nt = _norm_dict(target)
    norm_pair = {"candidate": nc, "target": nt}

    # 1. Exact existing source identity always wins
    if same_source_identity:
        return MatchEvaluation(
            status=EXACT_MATCH,
            score=1.0,
            auto_merge_allowed=True,
            evidence={"reason": "exact_source_identity"},
            normalized_fields=norm_pair,
        )

    conflicts: list[str] = []
    # 2. Hard identifier conflicts
    if nc["gtin"] and nt["gtin"] and nc["gtin"] != nt["gtin"]:
        conflicts.append("gtin_mismatch")
    if nc["article_id"] and nt["article_id"] and nc["article_id"] != nt["article_id"]:
        conflicts.append("article_id_mismatch")
    if nc["brand"] and nt["brand"] and nc["brand"] != nt["brand"]:
        conflicts.append("brand_mismatch")
    if nc["material"] and nt["material"] and nc["material"] != nt["material"]:
        conflicts.append("material_mismatch")
    if nc["color"] and nt["color"] and nc["color"] != nt["color"]:
        conflicts.append("color_mismatch")
    if nc["size"] and nt["size"] and nc["size"] != nt["size"]:
        conflicts.append("size_mismatch")
    if nc["pack_size"] != nt["pack_size"] and (nc["pack_size"] is not None or nt["pack_size"] is not None):
        if (nc["pack_size"] or 1) != (nt["pack_size"] or 1):
            conflicts.append("pack_size_mismatch")

    sim = title_similarity(nc["title"], nt["title"])

    # 3. Verified GTIN cross-source match (only if zero hard conflicts!)
    if nc["gtin"] and nt["gtin"] and nc["gtin"] == nt["gtin"]:
        if conflicts:
            return MatchEvaluation(
                status=CONFLICT,
                score=sim,
                auto_merge_allowed=False,
                conflict_reasons=tuple(conflicts),
                evidence={"gtin_equal": True, "title_similarity": sim},
                normalized_fields=norm_pair,
            )
        return MatchEvaluation(
            status=EXACT_MATCH,
            score=1.0,
            auto_merge_allowed=True,
            evidence={"reason": "verified_gtin_match", "title_similarity": sim},
            normalized_fields=norm_pair,
        )

    # 4. Any hard conflict blocks merging
    if conflicts:
        return MatchEvaluation(
            status=CONFLICT,
            score=sim,
            auto_merge_allowed=False,
            conflict_reasons=tuple(conflicts),
            evidence={"title_similarity": sim},
            normalized_fields=norm_pair,
        )

    # 5. Category gate
    cat_same = (not nc["category"] or not nt["category"] or nc["category"] == nt["category"])
    brand_same = bool(nc["brand"] and nt["brand"] and nc["brand"] == nt["brand"])
    article_same = bool(nc["article_id"] and nt["article_id"] and nc["article_id"] == nt["article_id"])

    # Never auto-merge without GTIN/source identity — route to founder review
    if cat_same and brand_same and (article_same or sim >= 0.72):
        return MatchEvaluation(
            status=POSSIBLE_MATCH,
            score=round(max(sim, 0.85 if article_same else sim), 4),
            auto_merge_allowed=False,
            evidence={"brand_match": True, "article_match": article_same, "title_similarity": sim},
            normalized_fields=norm_pair,
        )

    if cat_same and sim >= 0.45:
        return MatchEvaluation(
            status=SIMILAR_PRODUCT,
            score=sim,
            auto_merge_allowed=False,
            evidence={"brand_match": brand_same, "title_similarity": sim},
            normalized_fields=norm_pair,
        )

    return MatchEvaluation(
        status=NO_MATCH,
        score=sim,
        auto_merge_allowed=False,
        evidence={"title_similarity": sim},
        normalized_fields=norm_pair,
    )
