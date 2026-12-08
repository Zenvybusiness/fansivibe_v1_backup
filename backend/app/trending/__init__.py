"""M14 Trending package — provider-agnostic domain only (no DB, no keys)."""

from app.trending.domain import (
    ProductCandidate,
    Trend,
    TrendSignal,
    build_trends,
    is_synthetic_signal,
    load_test_adapter,
    matched_products,
    normalize_term,
    real_signals,
    score_trend,
)

__all__ = [
    "ProductCandidate",
    "Trend",
    "TrendSignal",
    "build_trends",
    "is_synthetic_signal",
    "load_test_adapter",
    "matched_products",
    "normalize_term",
    "real_signals",
    "score_trend",
]
