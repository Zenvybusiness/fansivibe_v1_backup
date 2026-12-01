"""Canonical scalar vocabulary and wire mappings for profile attributes."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class _StyleScalar:
    wire: str
    choices: frozenset[str] | None  # None explicitly selects trimmed free text.
    aliases: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.choices is not None and not self.choices:
            raise ValueError(f"{self.wire} requires supported values")
        if set(self.aliases.values()) - (self.choices or frozenset()):
            raise ValueError(f"{self.wire} has an alias without a supported value")


_STYLE_SCALARS = {
    "face_shape": _StyleScalar(
        "faceShape",
        frozenset({"oval", "round", "square", "heart", "diamond", "rectangular"}),
        {"rectangle": "rectangular"},
    ),
    "skin_tone": _StyleScalar(
        "skinTone",
        frozenset(f"{prefix}{index:02d}" for prefix in ("w", "c") for index in range(6)),
    ),
    "body_type": _StyleScalar("bodyType", frozenset({"slim", "average", "curvy", "plus"})),
    "hair_type": _StyleScalar(
        "hairType", frozenset({"straight", "wavy", "curly", "coily"})
    ),
    "hair_density": _StyleScalar(
        "hairDensity", frozenset({"sparse", "medium", "dense"})
    ),
    "style_type": _StyleScalar("styleType", choices=None),
}
STYLE_PROFILE_DB_KEYS = {db: scalar.wire for db, scalar in _STYLE_SCALARS.items()}
STYLE_PROFILE_KEYS = {wire: db for db, wire in STYLE_PROFILE_DB_KEYS.items()}
STYLE_PROFILE_ALIASES = {db: db for db in STYLE_PROFILE_DB_KEYS}
