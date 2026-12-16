"""Tests for the summary numbers, counted from activity records (approved counting rules)."""

from datetime import date, datetime, timezone

from app.domain.models import WorkStatus
from app.services.person_activity import (
    PART_ASSIGNED,
    PART_AUTHOR,
    PART_COMPLETED,
    PART_MERGED,
    ActivityRecord,
    RecordKind,
    moved_to_part,
    records_in_window,
    summarize,
)
from app.services.reporting_window import ReportingWindow

WHEN = datetime(2026, 12, 4, 9, 0, tzinfo=timezone.utc)


def record(kind: RecordKind, reference: str = "X", parts: tuple[str, ...] = ("author",), **extra) -> ActivityRecord:
    return ActivityRecord(
        occurred_at=extra.pop("occurred_at", WHEN),
        kind=kind,
        reference=reference,
        title="Sample",
        project_key="DEMO",
        parts=parts,
        **extra,
    )


def moved(reference: str, before: WorkStatus, after: WorkStatus) -> ActivityRecord:
    """A status change this person made themselves."""
    return record(
        RecordKind.TICKET_STATUS_CHANGED, reference, (moved_to_part(after),), from_status=before, to_status=after
    )


def test_simple_counts_match_their_records():
    records = [
        record(RecordKind.COMMIT, "a1"),
        record(RecordKind.COMMIT, "a2"),
        record(RecordKind.PUSH, "p1", ("pushed",)),
        record(RecordKind.PR_OPENED, "#1"),
        record(RecordKind.PR_REVIEW, "#2", ("reviewer",)),
        record(RecordKind.TICKET_CREATED, "DEMO-1", ("created",)),
    ]

    summary = summarize(records)

    assert (summary.commits, summary.pushes, summary.prs_opened) == (2, 1, 1)
    assert (summary.reviews_submitted, summary.tickets_created) == (1, 1)


def test_merges_split_into_as_author_and_for_others():
    records = [
        record(RecordKind.PR_MERGED, "#1", (PART_AUTHOR,)),
        record(RecordKind.PR_MERGED, "#2", (PART_AUTHOR, PART_MERGED)),
        record(RecordKind.PR_MERGED, "#3", (PART_MERGED,)),
    ]

    summary = summarize(records)

    assert summary.prs_merged_as_author == 2
    assert summary.prs_merged_for_others == 1


def test_a_ticket_completed_twice_counts_once():
    credit = (PART_ASSIGNED, PART_COMPLETED)
    records = [
        record(RecordKind.TICKET_STATUS_CHANGED, "DEMO-1", credit),
        record(RecordKind.TICKET_STATUS_CHANGED, "DEMO-1", credit),  # reopened and completed again
    ]

    assert summarize(records).tickets_completed == 1


def test_completion_credit_alone_is_not_an_update():
    records = [record(RecordKind.TICKET_STATUS_CHANGED, "DEMO-1", (PART_ASSIGNED, PART_COMPLETED))]

    summary = summarize(records)

    assert summary.tickets_completed == 1
    assert summary.tickets_updated == 0
    assert summary.qa_actions == 0


def test_tickets_updated_counts_each_ticket_once():
    records = [
        moved("DEMO-1", WorkStatus.TO_DO, WorkStatus.IN_PROGRESS),
        record(RecordKind.TICKET_FIELD_UPDATED, "DEMO-1", ("updated priority",)),
        record(RecordKind.TICKET_REASSIGNED, "DEMO-2", ("reassigned",)),
    ]

    assert summarize(records).tickets_updated == 2


def test_qa_actions_are_this_persons_moves_into_or_out_of_qa():
    records = [
        moved("DEMO-1", WorkStatus.IN_PROGRESS, WorkStatus.IN_QA),  # into QA: counts
        moved("DEMO-2", WorkStatus.IN_QA, WorkStatus.DONE),  # out of QA: counts
        moved("DEMO-3", WorkStatus.IN_PROGRESS, WorkStatus.IN_REVIEW),  # not QA: does not count
    ]

    assert summarize(records).qa_actions == 2


def test_window_includes_its_start_and_excludes_its_end():
    start = datetime(2026, 12, 1, 19, 0, tzinfo=timezone.utc)
    end = datetime(2026, 12, 8, 19, 0, tzinfo=timezone.utc)
    window = ReportingWindow(
        start=date(2026, 12, 2),
        end=date(2026, 12, 8),
        start_utc=start,
        end_utc=end,
        earliest_available=date(2026, 5, 21),
        latest_available=date(2026, 12, 8),
        adjusted=False,
        notes=(),
    )
    records = [
        record(RecordKind.COMMIT, "at-start", occurred_at=start),
        record(RecordKind.COMMIT, "at-end", occurred_at=end),
    ]

    kept = records_in_window(records, window)

    assert [r.reference for r in kept] == ["at-start"]