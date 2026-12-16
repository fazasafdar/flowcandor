"""Tests for recording who made each ticket status change."""

from datetime import datetime, timezone

from app.domain.models import ItemType, StatusChange, WorkItem, WorkStatus

CREATED = datetime(2026, 11, 3, 9, 0, tzinfo=timezone.utc)
DONE = datetime(2026, 11, 7, 15, 30, tzinfo=timezone.utc)


def test_status_change_actor_defaults_to_unknown():
    change = StatusChange(at=CREATED, status=WorkStatus.TO_DO)

    assert change.actor_ref is None


def test_status_change_records_who_made_it():
    change = StatusChange(at=DONE, status=WorkStatus.DONE, actor_ref="demo-qa-1")

    assert change.actor_ref == "demo-qa-1"


def test_ticket_history_keeps_each_actor():
    ticket = WorkItem(
        key="DEMO-12",
        title="Fix the login page",
        project_key="DEMO",
        item_type=ItemType.BUG,
        created_at=CREATED,
        history=(
            StatusChange(at=CREATED, status=WorkStatus.TO_DO, actor_ref="demo-dev-2"),
            StatusChange(at=DONE, status=WorkStatus.DONE, actor_ref="demo-qa-1"),
        ),
        assignee_ref="demo-dev-1",
    )

    actors = [change.actor_ref for change in ticket.history]

    assert actors == ["demo-dev-2", "demo-qa-1"]