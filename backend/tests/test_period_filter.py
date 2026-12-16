"""Tests for the approved individual-activity period filters."""

from datetime import date, datetime, timezone

import pytest

from app.services.reporting_window import PERIOD_DAYS, InvalidDateRange, resolve_period

# 05:00 in Karachi on 12 November 2026 is 00:00 UTC.
KARACHI_SYNC = datetime(2026, 11, 12, 0, 0, tzinfo=timezone.utc)


def test_the_six_approved_periods_and_their_days():
    assert PERIOD_DAYS == {"7d": 7, "14d": 14, "30d": 30, "3m": 90, "6m": 180, "12m": 365}


@pytest.mark.parametrize("period, days", list(PERIOD_DAYS.items()))
def test_each_period_covers_its_exact_number_of_days_ending_on_the_sync_date(period, days):
    window = resolve_period(
        period, timezone_name="Asia/Karachi", connected_on=date(2025, 1, 1), last_sync_utc=KARACHI_SYNC
    )

    assert window.end == date(2026, 11, 12)
    assert window.days == days
    assert window.adjusted is False


def test_three_months_on_12_november_starts_on_15_august():
    window = resolve_period(
        "3m", timezone_name="Asia/Karachi", connected_on=date(2025, 1, 1), last_sync_utc=KARACHI_SYNC
    )

    assert window.start == date(2026, 8, 15)
    assert window.start_utc == datetime(2026, 8, 14, 19, 0, tzinfo=timezone.utc)  # midnight in Karachi


def test_period_before_the_connection_date_starts_at_connection_with_a_note():
    window = resolve_period(
        "30d", timezone_name="Asia/Karachi", connected_on=date(2026, 11, 1), last_sync_utc=KARACHI_SYNC
    )

    assert window.start == date(2026, 11, 1)
    assert window.adjusted is True
    assert any("2026-11-01" in note for note in window.notes)


def test_daylight_saving_is_handled():
    london_sync = datetime(2026, 11, 12, 5, 0, tzinfo=timezone.utc)  # 05:00 in London (winter time)

    window = resolve_period(
        "30d", timezone_name="Europe/London", connected_on=date(2025, 1, 1), last_sync_utc=london_sync
    )

    assert window.start == date(2026, 10, 14)
    # 14 October is still summer time in London (UTC+1), so local midnight is 23:00 UTC the day before.
    assert window.start_utc == datetime(2026, 10, 13, 23, 0, tzinfo=timezone.utc)
    assert window.end_utc == london_sync


def test_unknown_period_is_rejected():
    with pytest.raises(InvalidDateRange, match="Unknown period '5m'"):
        resolve_period(
            "5m", timezone_name="Asia/Karachi", connected_on=date(2025, 1, 1), last_sync_utc=KARACHI_SYNC
        )