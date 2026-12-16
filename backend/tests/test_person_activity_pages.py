"""Tests for showing one person's records 50 at a time (approved 2026-12-01)."""

from datetime import datetime, timedelta, timezone

import pytest

from app.services.person_activity import PAGE_SIZE, ActivityRecord, RecordKind, paginate

NEWEST = datetime(2026, 12, 7, 0, 0, tzinfo=timezone.utc)


def newest_first(count: int) -> list[ActivityRecord]:
    """``count`` commit records, one hour apart, newest first (the order build_records returns)."""
    return [
        ActivityRecord(
            occurred_at=NEWEST - timedelta(hours=number),
            kind=RecordKind.COMMIT,
            reference=f"c{number}",
            title="Commit",
            project_key="DEMO",
            parts=("author",),
        )
        for number in range(count)
    ]


def test_page_size_is_the_approved_50():
    assert PAGE_SIZE == 50


def test_first_page_holds_the_50_newest_and_the_full_total():
    page = paginate(newest_first(120), page=1)

    assert len(page.records) == 50
    assert page.records[0].reference == "c0"  # the newest
    assert page.total_records == 120
    assert page.total_pages == 3


def test_last_page_holds_the_remainder():
    page = paginate(newest_first(120), page=3)

    assert [record.reference for record in page.records] == [f"c{n}" for n in range(100, 120)]


def test_a_page_past_the_end_is_empty_but_keeps_the_total():
    page = paginate(newest_first(120), page=9)

    assert page.records == ()
    assert page.total_records == 120


def test_no_records_is_page_1_of_1():
    page = paginate([], page=1)

    assert page.total_records == 0
    assert page.total_pages == 1


@pytest.mark.parametrize("bad_page", [0, -1])
def test_page_numbers_start_at_1(bad_page):
    with pytest.raises(ValueError, match="Page must be 1 or more"):
        paginate(newest_first(3), page=bad_page)