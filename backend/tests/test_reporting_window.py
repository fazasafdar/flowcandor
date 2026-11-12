from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from app.services.reporting_window import (
    DEFAULT_RANGE_DAYS,
    InvalidDateRange,
    reporting_zone,
    resolve_window,
)

KARACHI_SYNC = datetime(2026, 11, 10, 5, 0, tzinfo=ZoneInfo("Asia/Karachi")).astimezone(timezone.utc)


def window(start=None, end=None, *, tz="Asia/Karachi", connected=date(2026, 4, 24), sync=KARACHI_SYNC):
    return resolve_window(start, end, timezone_name=tz, connected_on=connected, last_sync_utc=sync)


def test_default_window_is_last_seven_days_ending_on_last_sync_date():
    w = window()
    assert (w.start, w.end) == (date(2026, 11, 4), date(2026, 11, 10))
    assert w.days == DEFAULT_RANGE_DAYS
    assert not w.adjusted


def test_local_midnight_is_converted_to_utc_using_the_reporting_timezone():
    w = window(date(2026, 11, 4), date(2026, 11, 5))
    assert w.start_utc == datetime(2026, 11, 3, 19, 0, tzinfo=timezone.utc)  # 00:00 in Karachi (UTC+5)
    assert w.end_utc == datetime(2026, 11, 5, 19, 0, tzinfo=timezone.utc)


def test_window_never_extends_past_the_last_successful_sync():
    w = window(date(2026, 11, 9), date(2026, 11, 10))
    assert w.end_utc == KARACHI_SYNC


def test_end_after_latest_available_date_is_clamped_with_a_note():
    w = window(date(2026, 11, 1), date(2026, 11, 30))
    assert w.end == date(2026, 11, 10)
    assert w.adjusted and "last successful sync" in w.notes[0]


def test_history_starts_at_the_connection_date():
    w = window(date(2026, 1, 1), date(2026, 5, 1))
    assert w.start == date(2026, 4, 24)
    assert w.earliest_available == date(2026, 4, 24)
    assert "date the team was connected" in w.notes[0]


def test_history_is_limited_to_twelve_months():
    w = window(date(2024, 1, 1), date(2026, 11, 10), connected=date(2024, 1, 1))
    assert w.earliest_available == date(2025, 11, 11)
    assert w.start == date(2025, 11, 11)
    assert "12 months" in w.notes[0]


def test_reversed_range_is_rejected():
    with pytest.raises(InvalidDateRange):
        window(date(2026, 11, 8), date(2026, 11, 5))


def test_range_entirely_before_history_is_rejected():
    with pytest.raises(InvalidDateRange):
        window(date(2026, 1, 1), date(2026, 1, 31))


@pytest.mark.parametrize(
    ("day", "hours"),
    [(date(2026, 11, 1), 25), (date(2026, 3, 8), 23), (date(2026, 6, 1), 24)],
)
def test_daylight_saving_days_have_their_real_length(day, hours):
    sync = datetime(2026, 11, 10, 5, 0, tzinfo=ZoneInfo("America/New_York")).astimezone(timezone.utc)
    w = window(day, day, tz="America/New_York", connected=date(2026, 1, 1), sync=sync)
    assert w.end_utc - w.start_utc == timedelta(hours=hours)


def test_invalid_iana_identifier_is_rejected():
    with pytest.raises(ValueError):
        reporting_zone("Not/AZone")
    assert reporting_zone("Europe/London").key == "Europe/London"
