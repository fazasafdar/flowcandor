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
