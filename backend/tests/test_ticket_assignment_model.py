"""Tests for ticket assignment history and who owned a ticket at a given moment."""

from datetime import datetime, timezone

from app.domain.models import AssigneeChange, ItemType, StatusChange, WorkItem, WorkStatus


def at(day: int, hour: int = 9) -> datetime:
    """A UTC time on a day in November 2026."""
    return datetime(2026, 11, day, hour, 0, tzinfo=timezone.utc)


def make_ticket(**extra):
    return WorkItem(
        key="DEMO-12",
        title="Fix the login page",
        project_key="DEMO",
        item_type=ItemType.BUG,
        created_at=at(3),
        history=(StatusChange(at=at(3), status=WorkStatus.TO_DO),),
        **extra,
    )


def test_assignment_history_defaults_to_empty():
    ticket = make_ticket()

    assert ticket.assignment_history == ()
    assert ticket.assignee_as_of(at(7)) is None


def test_assignee_as_of_follows_reassignment():
    ticket = make_ticket(
        assignment_history=(
            AssigneeChange(at=at(3), assignee_ref="demo-dev-1", actor_ref="demo-qa-1"),
            AssigneeChange(at=at(5), assignee_ref="demo-dev-3", actor_ref="demo-qa-1"),
        ),
    )

    assert ticket.assignee_as_of(at(2)) is None  # before anyone was assigned
    assert ticket.assignee_as_of(at(4)) == "demo-dev-1"  # Ali owned it on 4 Nov
    assert ticket.assignee_as_of(at(7)) == "demo-dev-3"  # Demo Developer 3 owned it when it reached Done


def test_change_at_the_same_moment_counts():
    ticket = make_ticket(
        assignment_history=(AssigneeChange(at=at(7, 15), assignee_ref="demo-dev-3"),),
    )

    assert ticket.assignee_as_of(at(7, 15)) == "demo-dev-3"


def test_current_assignee_is_never_used_as_a_guess():
    ticket = make_ticket(assignee_ref="demo-dev-1")  # current assignee, but no history

    assert ticket.assignee_as_of(at(7)) is None


def test_ticket_can_become_unassigned():
    ticket = make_ticket(
        assignment_history=(
            AssigneeChange(at=at(3), assignee_ref="demo-dev-1"),
            AssigneeChange(at=at(6), assignee_ref=None),
        ),
    )

    assert ticket.assignee_as_of(at(7)) is None