"""Domain contract, schedule intelligence, and streak engine for H05.5-C.

Pure, deterministic calendar-date and schedule-revision logic derived from the
approved H04.9 prototype (`tool/home2_prototype/progress_data.dart`) and
Fansivibe governance rules.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Any, Iterable, Mapping, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ROUTINE_DOMAINS: frozenset[str] = frozenset(
    {
        "hair",
        "beard",
        "skin_appearance",
        "personal_style",
        "clothing_fit",
        "wardrobe",
        "occasion",
        "general",
    }
)

ROUTINE_LIFECYCLE_STATES: frozenset[str] = frozenset({"active", "paused", "archived"})
ROUTINE_SOURCES: frozenset[str] = frozenset({"user", "accepted_suggestion"})
SCHEDULE_KINDS: frozenset[str] = frozenset({"daily", "weekly", "custom_weekdays"})
CHECKIN_STATUSES: frozenset[str] = frozenset({"completed", "undone"})

MAX_ROUTINES_PER_USER = 30
CORRECTION_WINDOW_DAYS = 7

_ALLOWED_ROUTINE_TRANSITIONS: dict[str, frozenset[str]] = {
    "active": frozenset({"active", "paused", "archived"}),
    "paused": frozenset({"paused", "active", "archived"}),
    "archived": frozenset({"archived"}),
}


@dataclass(frozen=True)
class ScheduleRevision:
    """Immutable schedule revision effective from `effective_from` (inclusive)."""

    revision: int
    kind: str
    weekdays: tuple[int, ...]  # ISO weekdays 1 (Mon) .. 7 (Sun), sorted unique
    effective_from: date
    created_at: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "revision": self.revision,
            "kind": self.kind,
            "weekdays": list(self.weekdays),
            "effectiveFrom": self.effective_from.isoformat(),
            "createdAt": self.created_at,
        }

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any]) -> "ScheduleRevision":
        return cls(
            revision=int(raw["revision"]),
            kind=str(raw["kind"]),
            weekdays=tuple(sorted({int(d) for d in raw["weekdays"]})),
            effective_from=date.fromisoformat(str(raw["effectiveFrom"])),
            created_at=str(raw.get("createdAt") or ""),
        )


@dataclass(frozen=True)
class PausePeriod:
    """Pause window `[paused_on, resumed_on)` in routine-local calendar dates."""

    paused_on: date
    resumed_on: Optional[date] = None

    def contains(self, day: date) -> bool:
        if day < self.paused_on:
            return False
        if self.resumed_on is None:
            return True
        return day < self.resumed_on

    def to_dict(self) -> dict[str, Any]:
        return {
            "pausedOn": self.paused_on.isoformat(),
            "resumedOn": self.resumed_on.isoformat() if self.resumed_on is not None else None,
        }

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any]) -> "PausePeriod":
        resumed = raw.get("resumedOn")
        return cls(
            paused_on=date.fromisoformat(str(raw["pausedOn"])),
            resumed_on=date.fromisoformat(str(resumed)) if resumed else None,
        )


@dataclass(frozen=True)
class WeeklyActivitySummary:
    """Current Mon–Sun week scheduled activity summary in routine-local dates."""

    week_start: date
    week_end: date
    scheduled_days: int
    completed_days: int
    missed_days: int
    open_days: int
    completed_dates: tuple[date, ...]


@dataclass(frozen=True)
class RoutineStreakSummary:
    """Deterministic derived streak and period counts."""

    current_streak: int
    longest_streak: int
    completed_eligible_periods: int
    missed_eligible_periods: int
    open_current_period: bool
    today_eligible: bool
    today_completed: bool
    weekly_summary: WeeklyActivitySummary


def validate_timezone(tz_name: str) -> str:
    """Validate and return canonical IANA timezone string."""
    cleaned = tz_name.strip()
    if not cleaned or len(cleaned) > 64:
        raise ValueError("timezone must be a valid IANA timezone")
    try:
        ZoneInfo(cleaned)
    except ZoneInfoNotFoundError as exc:
        raise ValueError(f"unknown IANA timezone: {cleaned}") from exc
    return cleaned


def local_today(now_utc: datetime, tz_name: str) -> date:
    """Resolve the routine's local calendar date from a UTC instant."""
    aware = now_utc if now_utc.tzinfo is not None else now_utc.replace(tzinfo=timezone.utc)
    return aware.astimezone(ZoneInfo(validate_timezone(tz_name))).date()


def normalize_schedule(kind: str, weekdays: Optional[Iterable[int]]) -> tuple[str, tuple[int, ...]]:
    """Validate and normalize schedule kind + ISO weekdays (1=Mon .. 7=Sun)."""
    if kind not in SCHEDULE_KINDS:
        raise ValueError(f"unsupported schedule kind: {kind}")
    if kind == "daily":
        return ("daily", (1, 2, 3, 4, 5, 6, 7))
    if weekdays is None:
        raise ValueError("weekdays are required for weekly and custom_weekdays schedules")
    cleaned = tuple(sorted({int(d) for d in weekdays}))
    if not cleaned or any(d < 1 or d > 7 for d in cleaned):
        raise ValueError("weekdays must contain ISO weekday numbers 1..7")
    if kind == "weekly" and len(cleaned) != 1:
        raise ValueError("weekly schedule must specify exactly one scheduled weekday")
    return (kind, cleaned)


def validate_routine_transition(current_status: str, next_status: str) -> None:
    """Enforce monotonic archive and valid pause/resume transitions."""
    if next_status not in ROUTINE_LIFECYCLE_STATES:
        raise ValueError(f"unsupported lifecycle_state: {next_status}")
    allowed = _ALLOWED_ROUTINE_TRANSITIONS.get(current_status)
    if allowed is None or next_status not in allowed:
        raise ValueError(f"cannot transition routine from {current_status} to {next_status}")


def schedule_at(revisions: Iterable[ScheduleRevision], day: date) -> Optional[ScheduleRevision]:
    """Return the schedule revision effective on `day`, or None if before start."""
    applicable = [rev for rev in revisions if rev.effective_from <= day]
    if not applicable:
        return None
    applicable.sort(key=lambda r: (r.effective_from, r.revision))
    return applicable[-1]


def is_paused_on(pause_periods: Iterable[PausePeriod], day: date) -> bool:
    return any(p.contains(day) for p in pause_periods)


def is_eligible_on(
    *,
    day: date,
    started_on: date,
    revisions: Iterable[ScheduleRevision],
    pause_periods: Iterable[PausePeriod],
) -> tuple[bool, Optional[ScheduleRevision]]:
    """Return (eligible, active_revision) for `day`."""
    if day < started_on:
        return (False, None)
    if is_paused_on(pause_periods, day):
        return (False, None)
    rev = schedule_at(revisions, day)
    if rev is None:
        return (False, None)
    return (day.isoweekday() in rev.weekdays, rev)


def next_schedule_revisions(
    existing: list[ScheduleRevision],
    *,
    today: date,
    has_completed_today: bool,
    kind: str,
    weekdays: tuple[int, ...],
    new_revision_number: int,
    now_iso: str,
) -> list[ScheduleRevision]:
    """Append a new schedule revision without rewriting elapsed history.

    If today already has a completed check-in, the new schedule takes effect
    tomorrow so today's confirmed check-in retains its applicable revision.
    """
    effective_from = today + timedelta(days=1) if has_completed_today else today
    kept = [rev for rev in existing if rev.effective_from < effective_from]
    kept.append(
        ScheduleRevision(
            revision=new_revision_number,
            kind=kind,
            weekdays=weekdays,
            effective_from=effective_from,
            created_at=now_iso,
        )
    )
    return kept


def compute_routine_streaks(
    *,
    started_on: date,
    revisions: list[ScheduleRevision],
    pause_periods: list[PausePeriod],
    completed_dates: set[date],
    today: date,
) -> RoutineStreakSummary:
    """Deterministically compute current/longest streaks and weekly summary."""
    running = 0
    longest = 0
    completed_eligible = 0
    missed_eligible = 0

    day = started_on
    while day <= today:
        eligible, _ = is_eligible_on(
            day=day,
            started_on=started_on,
            revisions=revisions,
            pause_periods=pause_periods,
        )
        if eligible:
            if day in completed_dates:
                completed_eligible += 1
                running += 1
                if running > longest:
                    longest = running
            elif day < today:
                missed_eligible += 1
                running = 0
        day += timedelta(days=1)

    today_eligible, _ = is_eligible_on(
        day=today,
        started_on=started_on,
        revisions=revisions,
        pause_periods=pause_periods,
    )
    today_completed = today in completed_dates
    open_current_period = today_eligible and not today_completed

    # Current Mon-Sun week summary in routine-local calendar dates
    week_start = today - timedelta(days=today.isoweekday() - 1)
    week_end = week_start + timedelta(days=6)
    w_scheduled = 0
    w_completed = 0
    w_missed = 0
    w_open = 0
    w_completed_dates: list[date] = []

    cursor = week_start
    while cursor <= week_end:
        eligible, _ = is_eligible_on(
            day=cursor,
            started_on=started_on,
            revisions=revisions,
            pause_periods=pause_periods,
        )
        if eligible:
            w_scheduled += 1
            if cursor in completed_dates:
                w_completed += 1
                w_completed_dates.append(cursor)
            elif cursor < today:
                w_missed += 1
            else:
                w_open += 1
        cursor += timedelta(days=1)

    return RoutineStreakSummary(
        current_streak=running,
        longest_streak=longest,
        completed_eligible_periods=completed_eligible,
        missed_eligible_periods=missed_eligible,
        open_current_period=open_current_period,
        today_eligible=today_eligible,
        today_completed=today_completed,
        weekly_summary=WeeklyActivitySummary(
            week_start=week_start,
            week_end=week_end,
            scheduled_days=w_scheduled,
            completed_days=w_completed,
            missed_days=w_missed,
            open_days=w_open,
            completed_dates=tuple(w_completed_dates),
        ),
    )
