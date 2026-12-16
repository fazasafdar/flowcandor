"""Tests for turning Jira ticket facts into one person's activity records."""

from datetime import date, datetime, timezone

from app.domain.models import (
    AssigneeChange,
    DataSourceInfo,
    ItemType,
    StatusChange,
    TeamActivity,
    TicketUpdate,
    WorkItem,
    WorkStatus,
)
from app.services.person_activity import (
    PART_ASSIGNED,
    PART_COMPLETED,
    PART_CREATED,
    PART_REASSIGNED,
    RecordKind,
    build_records,
    current_work,
)

CREATED = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)
LATER = datetime(2026, 12, 2, 11, 0, tzinfo=timezone.utc)


def make_activity(**changes) -> TeamActivity:
    """A small sample team with no activity. Pass keyword arguments to add work items and so on."""
    values = {
        "organization_name": "Sample Organization",
        "team_id": "demo-team",
        "team_name": "Sample Product Team",
        "timezone": "Asia/Karachi",
        "connected_on": date(2026, 5, 21),
        "last_successful_sync_at": datetime(2026, 12, 7, 0, 0, tzinfo=timezone.utc),
        "data_source": DataSourceInfo(kind="demo", label="Sample data", disclaimer="Sample data only."),
        "projects": (),
        "work_items": (),
        "pull_requests": (),
        "commits": (),
    }
    values.update(changes)
    return TeamActivity(**values)


def make_ticket(**changes) -> WorkItem:
    """A sample ticket created by demo-qa-1 and assigned to demo-dev-1 at creation."""
    values = {
        "key": "DEMO-408",
        "title": "SMS verification step",
        "project_key": "DEMO",
        "item_type": ItemType.BUG,
        "created_at": CREATED,
        "history": (StatusChange(at=CREATED, status=WorkStatus.TO_DO, actor_ref="demo-qa-1"),),
        "assignee_ref": "demo-dev-1",
        "creator_ref": "demo-qa-1",
        "assignment_history": (AssigneeChange(at=CREATED, assignee_ref="demo-dev-1", actor_ref="demo-qa-1"),),
    }
    values.update(changes)
    return WorkItem(**values)


def records_of(kind: RecordKind, person_ref: str, activity: TeamActivity):
    return [record for record in build_records(activity, person_ref) if record.kind == kind]


def test_a_created_ticket_appears_for_its_creator_with_its_first_status():
    activity = make_activity(work_items=(make_ticket(),))

    created = records_of(RecordKind.TICKET_CREATED, "demo-qa-1", activity)

    assert len(created) == 1
    assert created[0].reference == "DEMO-408"
    assert created[0].parts == (PART_CREATED,)
    assert created[0].status == "To do"
    assert records_of(RecordKind.TICKET_CREATED, "demo-dev-1", activity) == []


def test_assignment_at_creation_is_not_a_reassignment():
    activity = make_activity(work_items=(make_ticket(),))

    assert records_of(RecordKind.TICKET_REASSIGNED, "demo-qa-1", activity) == []


def test_a_later_reassignment_appears_for_the_person_who_made_it():
    assignments = (
        AssigneeChange(at=CREATED, assignee_ref="demo-dev-1", actor_ref="demo-qa-1"),
        AssigneeChange(at=LATER, assignee_ref="demo-dev-2", actor_ref="demo-dev-1"),
    )
    activity = make_activity(work_items=(make_ticket(assignment_history=assignments),))

    reassigned = records_of(RecordKind.TICKET_REASSIGNED, "demo-dev-1", activity)

    assert [record.occurred_at for record in reassigned] == [LATER]
    assert reassigned[0].parts == (PART_REASSIGNED,)


def test_a_field_update_shows_only_the_field_name():
    update = TicketUpdate(at=LATER, field="priority", actor_ref="demo-dev-1")
    activity = make_activity(work_items=(make_ticket(updates=(update,)),))

    updated = records_of(RecordKind.TICKET_FIELD_UPDATED, "demo-dev-1", activity)

    assert len(updated) == 1
    assert updated[0].person_part == "updated priority"
DONE_AT = datetime(2026, 12, 4, 15, 0, tzinfo=timezone.utc)


def history_to_done(done_by: str | None) -> tuple[StatusChange, ...]:
    """To do -> In progress -> In QA -> Done, with the final move made by ``done_by``."""
    return (
        StatusChange(at=CREATED, status=WorkStatus.TO_DO, actor_ref="demo-qa-1"),
        StatusChange(at=LATER, status=WorkStatus.IN_PROGRESS, actor_ref="demo-dev-1"),
        StatusChange(at=datetime(2026, 12, 3, 10, 0, tzinfo=timezone.utc), status=WorkStatus.IN_QA, actor_ref="demo-dev-1"),
        StatusChange(at=DONE_AT, status=WorkStatus.DONE, actor_ref=done_by),
    )


def done_record(person_ref: str, activity: TeamActivity):
    return [r for r in records_of(RecordKind.TICKET_STATUS_CHANGED, person_ref, activity) if r.occurred_at == DONE_AT]


def test_moving_your_own_ticket_to_done_is_one_record_with_all_parts():
    activity = make_activity(work_items=(make_ticket(history=history_to_done("demo-dev-1")),))

    [record] = done_record("demo-dev-1", activity)

    assert record.person_part == "assigned, completed, moved to Done"


def test_qa_moving_a_ticket_to_done_credits_the_assignee_with_completion():
    activity = make_activity(work_items=(make_ticket(history=history_to_done("demo-qa-1")),))

    [qa_record] = done_record("demo-qa-1", activity)
    [developer_record] = done_record("demo-dev-1", activity)

    assert qa_record.person_part == "moved to Done"
    assert developer_record.parts == (PART_ASSIGNED, PART_COMPLETED)


def test_completion_credit_uses_the_assignee_at_that_moment_not_today():
    assignments = (
        AssigneeChange(at=CREATED, assignee_ref="demo-dev-1", actor_ref="demo-qa-1"),
        AssigneeChange(at=datetime(2026, 12, 5, 9, 0, tzinfo=timezone.utc), assignee_ref="demo-dev-2"),
    )
    ticket = make_ticket(history=history_to_done("demo-qa-1"), assignment_history=assignments, assignee_ref="demo-dev-2")
    activity = make_activity(work_items=(ticket,))

    assert [r.parts for r in done_record("demo-dev-1", activity)] == [(PART_ASSIGNED, PART_COMPLETED)]
    assert done_record("demo-dev-2", activity) == []


def test_an_automation_completing_a_ticket_still_credits_the_assignee():
    activity = make_activity(work_items=(make_ticket(history=history_to_done(None)),))

    [record] = done_record("demo-dev-1", activity)

    assert record.parts == (PART_ASSIGNED, PART_COMPLETED)


def test_creation_is_not_a_status_change():
    activity = make_activity(work_items=(make_ticket(),))

    assert records_of(RecordKind.TICKET_STATUS_CHANGED, "demo-qa-1", activity) == []


def test_a_move_into_qa_records_the_status_before_and_after():
    activity = make_activity(work_items=(make_ticket(history=history_to_done("demo-qa-1")),))

    [into_qa] = [
        r for r in records_of(RecordKind.TICKET_STATUS_CHANGED, "demo-dev-1", activity)
        if r.to_status == WorkStatus.IN_QA
    ]

    assert into_qa.from_status == WorkStatus.IN_PROGRESS
    assert into_qa.person_part == "moved to In QA"


def ticket_in(key: str, status: WorkStatus, assignee: str = "demo-dev-1") -> WorkItem:
    """A ticket that moved from To do into ``status``, assigned to ``assignee``."""
    history = (StatusChange(at=CREATED, status=WorkStatus.TO_DO, actor_ref="demo-qa-1"),)
    if status != WorkStatus.TO_DO:
        history += (StatusChange(at=LATER, status=status, actor_ref=assignee),)
    return make_ticket(key=key, history=history, assignee_ref=assignee)


def test_snapshot_is_as_of_the_last_sync():
    activity = make_activity(work_items=(ticket_in("DEMO-1", WorkStatus.IN_PROGRESS),))

    assert current_work(activity, "demo-dev-1").as_of == activity.last_successful_sync_at


def test_done_tickets_and_other_peoples_tickets_are_not_outstanding():
    activity = make_activity(
        work_items=(
            ticket_in("DEMO-1", WorkStatus.IN_PROGRESS),
            ticket_in("DEMO-2", WorkStatus.DONE),
            ticket_in("DEMO-3", WorkStatus.IN_QA, assignee="demo-dev-2"),
        )
    )

    work = current_work(activity, "demo-dev-1")

    assert [ticket.key for ticket in work.open_tickets] == ["DEMO-1"]
    assert work.outstanding_tickets == 1


def test_work_in_progress_excludes_to_do_and_blocked():
    activity = make_activity(
        work_items=(
            ticket_in("DEMO-1", WorkStatus.TO_DO),
            ticket_in("DEMO-2", WorkStatus.BLOCKED),
            ticket_in("DEMO-3", WorkStatus.IN_PROGRESS),
            ticket_in("DEMO-4", WorkStatus.IN_REVIEW),
            ticket_in("DEMO-5", WorkStatus.IN_QA),
        )
    )

    work = current_work(activity, "demo-dev-1")

    assert work.outstanding_tickets == 5
    assert work.work_in_progress == 3


def test_open_tickets_are_most_urgent_first():
    activity = make_activity(
        work_items=(
            ticket_in("DEMO-1", WorkStatus.TO_DO),
            ticket_in("DEMO-2", WorkStatus.IN_PROGRESS),
            ticket_in("DEMO-3", WorkStatus.BLOCKED),
        )
    )

    statuses = [ticket.status_label for ticket in current_work(activity, "demo-dev-1").open_tickets]

    assert statuses == ["Blocked", "In progress", "To do"]


def test_since_when_is_the_moment_it_entered_its_status():
    activity = make_activity(work_items=(ticket_in("DEMO-1", WorkStatus.IN_QA),))

    [ticket] = current_work(activity, "demo-dev-1").open_tickets

    assert ticket.in_status_since == LATER