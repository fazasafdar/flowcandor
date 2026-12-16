"""Tests for the activity record shape (approved 2026-12-07)."""

from datetime import datetime, timezone

import pytest

from app.services.person_activity import PART_ASSIGNED, PART_COMPLETED, ActivityRecord, RecordKind

WHEN = datetime(2026, 12, 4, 9, 14, tzinfo=timezone.utc)

# Written out by hand on purpose: the test states the approved answer instead of copying the code's logic.
EXPECTED_SOURCE = {
    RecordKind.COMMIT: "github",
    RecordKind.PUSH: "github",
    RecordKind.PR_OPENED: "github",
    RecordKind.PR_MERGED: "github",
    RecordKind.PR_REVIEW: "github",
    RecordKind.TICKET_CREATED: "jira",
    RecordKind.TICKET_STATUS_CHANGED: "jira",
    RecordKind.TICKET_REASSIGNED: "jira",
    RecordKind.TICKET_FIELD_UPDATED: "jira",
}


def make_record(**changes) -> ActivityRecord:
    """Build a sample record. Pass keyword arguments to change any field."""
    values = {
        "occurred_at": WHEN,
        "kind": RecordKind.TICKET_STATUS_CHANGED,
        "reference": "DEMO-408",
        "title": "SMS verification step",
        "project_key": "DEMO",
        "parts": (PART_ASSIGNED, PART_COMPLETED),
    }
    values.update(changes)
    return ActivityRecord(**values)


def test_there_are_exactly_the_nine_approved_kinds():
    assert set(RecordKind) == set(EXPECTED_SOURCE)


@pytest.mark.parametrize("kind, source", list(EXPECTED_SOURCE.items()))
def test_source_is_worked_out_from_the_kind(kind, source):
    record = make_record(kind=kind)

    assert record.source == source


def test_parts_are_shown_as_one_label():
    record = make_record(parts=(PART_ASSIGNED, PART_COMPLETED, "moved to Done"))

    assert record.person_part == "assigned, completed, moved to Done"


def test_a_record_without_a_part_is_rejected():
    with pytest.raises(ValueError, match="must say what this person's part was"):
        make_record(parts=())