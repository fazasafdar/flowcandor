"""Reporting windows: turn a requested local date range into exact UTC boundaries.

Approved rules applied here:
- Dates are calendar days in the organization's IANA reporting timezone (daylight-saving aware).
- History is available for up to 12 months and only from the date of connection (no initial backfill).
- Data is complete only up to the last successful sync, so the window never extends past it.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

HISTORY_LIMIT_MONTHS = 12
DEFAULT_RANGE_DAYS = 7
#: Approved individual-activity periods: code -> exact number of days. The end date counts as one of the days.
PERIOD_DAYS: dict[str, int] = {"7d": 7, "14d": 14, "30d": 30, "3m": 90, "6m": 180, "12m": 365}


class InvalidDateRange(ValueError):
    """The requested range cannot be served (reversed, or entirely outside the available history)."""


@dataclass(frozen=True)
class ReportingWindow:
    start: date  # inclusive, reporting timezone
    end: date  # inclusive, reporting timezone
    start_utc: datetime  # inclusive
    end_utc: datetime  # exclusive; capped at the last successful sync
    earliest_available: date
    latest_available: date
    adjusted: bool
    notes: tuple[str, ...]

    @property
    def days(self) -> int:
        return (self.end - self.start).days + 1


def reporting_zone(identifier: str) -> ZoneInfo:
    """Return the IANA zone, rejecting invalid identifiers."""
    try:
        return ZoneInfo(identifier)
    except (ZoneInfoNotFoundError, ValueError) as error:
        raise ValueError(f"Not a valid IANA timezone identifier: {identifier!r}") from error


def one_year_before(day: date) -> date:
    try:
        return day.replace(year=day.year - 1)
    except ValueError:  # 29 February
        return day.replace(year=day.year - 1, day=28)


def local_midnight_utc(day: date, zone: ZoneInfo) -> datetime:
    return datetime.combine(day, time.min, tzinfo=zone).astimezone(timezone.utc)


def available_range(connected_on: date, last_sync_utc: datetime, zone: ZoneInfo) -> tuple[date, date]:
    latest = last_sync_utc.astimezone(zone).date()
    earliest = max(connected_on, one_year_before(latest) + timedelta(days=1))
    return earliest, latest


def resolve_window(
    requested_start: date | None,
    requested_end: date | None,
    *,
    timezone_name: str,
    connected_on: date,
    last_sync_utc: datetime,
) -> ReportingWindow:
    zone = reporting_zone(timezone_name)
    earliest, latest = available_range(connected_on, last_sync_utc, zone)

    end = requested_end or latest
    start = requested_start or max(earliest, end - timedelta(days=DEFAULT_RANGE_DAYS - 1))
    if start > end:
        raise InvalidDateRange("The start date must be on or before the end date.")
    if end < earliest or start > latest:
        raise InvalidDateRange(
            f"No history for that period. Data is available from {earliest.isoformat()} to {latest.isoformat()}."
        )

    notes: list[str] = []
    if start < earliest:
        start = earliest
        if earliest == connected_on:
            notes.append(f"History starts on {connected_on.isoformat()}, the date the team was connected.")
        else:
            notes.append(f"History is limited to the last {HISTORY_LIMIT_MONTHS} months.")
    if end > latest:
        end = latest
        notes.append(f"Data is available up to the last successful sync on {latest.isoformat()}.")

    end_utc = min(local_midnight_utc(end + timedelta(days=1), zone), last_sync_utc)
    return ReportingWindow(
        start=start,
        end=end,
        start_utc=local_midnight_utc(start, zone),
        end_utc=end_utc,
        earliest_available=earliest,
        latest_available=latest,
        adjusted=bool(notes),
        notes=tuple(notes),
    )


def resolve_period(
    period: str,
    *,
    timezone_name: str,
    connected_on: date,
    last_sync_utc: datetime,
) -> ReportingWindow:
    """Turn an approved period code (``7d`` … ``12m``) into an exact reporting window.

    The window ends on the date of the last successful sync (in the reporting timezone) and covers exactly
    ``PERIOD_DAYS[period]`` days, counting that end date. ``resolve_window`` then applies the usual rules: the
    connection-date limit (with a note), daylight saving and the sync cut-off.
    """
    if period not in PERIOD_DAYS:
        raise InvalidDateRange(f"Unknown period {period!r}. Choose one of: {', '.join(PERIOD_DAYS)}.")
    zone = reporting_zone(timezone_name)
    _, latest = available_range(connected_on, last_sync_utc, zone)
    start = latest - timedelta(days=PERIOD_DAYS[period] - 1)
    return resolve_window(
        start,
        latest,
        timezone_name=timezone_name,
        connected_on=connected_on,
        last_sync_utc=last_sync_utc,
    )
