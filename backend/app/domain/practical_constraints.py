"""Explicit shopping and time constraints stored in UserState.preferences."""

from app.api.errors import validation

CURRENCIES = {
    "INR": "Indian rupee", "USD": "US dollar", "EUR": "Euro",
    "GBP": "British pound", "CAD": "Canadian dollar", "AUD": "Australian dollar",
}
BUDGET_KEYS = {"min_budget", "max_budget", "budget_currency"}


def validate_budget(current: dict, patch: dict) -> None:
    merged = {**current, **patch}
    minimum, maximum, currency = (
        merged.get(key) for key in ("min_budget", "max_budget", "budget_currency")
    )
    error = None
    if minimum is not None and currency not in CURRENCIES:
        error = "Choose a currency for the minimum budget"
    elif minimum is not None and maximum is not None and minimum > maximum:
        error = "Minimum budget must be at most the maximum budget"
    elif currency is not None and currency != current.get("budget_currency") and any(
        current.get(key) is not None and merged.get(key) is not None and key not in patch
        for key in ("min_budget", "max_budget")
    ):
        error = "Re-enter each retained amount when changing currency"
    if error:
        raise validation([{"field": "practicalConstraints", "error": error}])
