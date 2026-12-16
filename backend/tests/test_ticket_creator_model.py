"""Tests for recording who created each ticket."""

from datetime import datetime, timezone

from app.domain.models import ItemType, StatusChange, WorkItem, WorkStatus

CREATED = datetime(2026, 11, 3, 9, 0, tzinfo=timezone.utc)


def make_ticket(**extra):
    """Build a simple ticket; ``extra`` lets each test add or change fields."""
    return WorkItem(
        key="DEMO-12",
        title="Fix the login page",
        project_key="DEMO",
        item_type=ItemType.BUG,
        created_at=CREATED,
        history=(StatusChange(at=CREATED, status=WorkStatus.TO_DO),),
        **extra,
    )


def test_ticket_creator_defaults_to_unknown():
    ticket = make_ticket()

    assert ticket.creator_ref is None


def test_ticket_records_who_created_it():
    ticket = make_ticket(creator_ref="demo-qa-1")

    assert ticket.creator_ref == "demo-qa-1"


def test_creator_and_assignee_can_be_different_people():
    ticket = make_ticket(creator_ref="demo-qa-1", assignee_ref="demo-dev-1")

    assert ticket.creator_ref == "demo-qa-1"
    assert ticket.assignee_ref == "demo-dev-1"