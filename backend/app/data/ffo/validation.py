"""FFO Draft 2020-12 validation for corpus records and trend projections."""

from __future__ import annotations

from datetime import datetime
from functools import lru_cache
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

from app.data.ffo import FFO_VERSION, list_schemas, load_schema


def _errors(
    validator: Draft202012Validator,
    instance: Any,
    *,
    prefix: tuple[str, ...] = (),
    separator: str = "/",
) -> list[str]:
    """Deterministic (path-sorted) violation messages; empty means valid."""
    errors = sorted(
        validator.iter_errors(instance),
        key=lambda error: tuple(map(str, error.absolute_path)),
    )
    messages = []
    for error in errors:
        path = separator.join((*prefix, *map(str, error.absolute_path)))
        messages.append(f"{path or '<root>'}: {error.message}")
    return messages


_TREND_VALIDATOR = Draft202012Validator(load_schema("trend"))
_TREND_SIGNAL_VALIDATOR = Draft202012Validator(load_schema("trend_signal"))
_CORPUS_FORMATS = FormatChecker(formats=())


@_CORPUS_FORMATS.checks("date-time", raises=ValueError)
def _is_iso_timestamp(value: Any) -> bool:
    """Keep the existing ISO parsing behavior without optional format dependencies."""
    if isinstance(value, str):
        datetime.fromisoformat(value)
    return True


@lru_cache(maxsize=None)
def _corpus_validator(name: str) -> Draft202012Validator:
    schema = load_schema(name)
    if (
        schema.get("$schema") != Draft202012Validator.META_SCHEMA["$id"]
        or schema.get("x-ffo-version") != FFO_VERSION
    ):
        raise ValueError(f"{name}: unsupported FFO schema dialect or version")
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, format_checker=_CORPUS_FORMATS)


def corpus_schema_errors(name: str, instance: Any, *, root: str = "") -> list[str]:
    """Validate against a registered corpus schema without normalizing data."""
    if name not in list_schemas():
        return [f"{root or 'entity_kind'}: unregistered FFO schema {name!r}"]
    return _errors(
        _corpus_validator(name), instance, prefix=(root,) if root else (), separator="."
    )


def trend_errors(instance: Any) -> list[str]:
    """Violations of the authoritative ``trend.schema.json`` ([] == valid)."""
    return _errors(_TREND_VALIDATOR, instance)


def trend_signal_errors(instance: Any) -> list[str]:
    """Violations of the authoritative ``trend_signal.schema.json``."""
    return _errors(_TREND_SIGNAL_VALIDATOR, instance)
