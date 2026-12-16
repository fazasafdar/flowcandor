"""Tests for recording other ticket updates (field name only, never contents)."""

from dataclasses import fields
from datetime import datetime, timezone

from app.domain.models import ItemType, StatusChange, TicketUpdate, WorkItem, WorkStatus

CREATED = datetime(2026, 11, 3, 9, 0, tzinfo=timezone.utc)
EDITED = datetime(2026, 11, 6, 11, 0, tzinfo=timezone.utc)


def make_ticket(**extra):
    return WorkItem(
        key="DEMO-12",
        title="Fix the login page",
        project_key="DEMO",
        item_type=ItemType.BUG,
        created_at=CREATED,
        history=(StatusChange(at=CREATED, status=WorkStatus.TO_DO),),
        **extra,
    )


def test_updates_default_to_empty():
    ticket = make_ticket()

    assert ticket.updates == ()


def test_update_records_when_which_field_and_who():
    update = TicketUpdate(at=EDITED, field="priority", actor_ref="demo-dev-1")
    ticket = make_ticket(updates=(update,))

    assert ticket.updates[0].field == "priority"
    assert ticket.updates[0].actor_ref == "demo-dev-1"
    assert ticket.updates[0].at == EDITED


def test_update_actor_defaults_to_unknown():
    update = TicketUpdate(at=EDITED, field="description")

    assert update.actor_ref is None


def test_update_never_stores_field_contents():
    stored = {f.name for f in fields(TicketUpdate)}

    assert stored == {"at", "field", "actor_ref"}