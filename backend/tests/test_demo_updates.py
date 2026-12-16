"""Tests for sample ticket updates (sample-data simulation rules)."""

from datetime import datetime, timezone

from app.domain.models import WorkStatus
from app.repositories.demo import generate_demo_activity

NOW = datetime(2026, 11, 30, 3, 0, tzinfo=timezone.utc)  # 08:00 in Karachi, after the 05:00 sync

ALLOWED_FIELDS = {"priority", "description", "labels", "due date", "story points"}


def test_each_ticket_has_zero_to_two_updates_of_allowed_fields():
    team = generate_demo_activity(NOW)

    for ticket in team.work_items:
        assert 0 <= len(ticket.updates) <= 2
        for update in ticket.updates:
            assert update.field in ALLOWED_FIELDS


def test_updates_are_made_by_the_owner_or_the_creator():
    team = generate_demo_activity(NOW)

    for ticket in team.work_items:
        for update in ticket.updates:
            assert update.actor_ref in (ticket.assignee_ref, ticket.creator_ref)


def test_updates_happen_while_the_ticket_is_open_and_before_the_sync():
    team = generate_demo_activity(NOW)

    for ticket in team.work_items:
        last = ticket.history[-1]
        end = last.at if last.status == WorkStatus.DONE else team.last_successful_sync_at
        for update in ticket.updates:
            assert ticket.created_at <= update.at <= end
            assert update.at < team.last_successful_sync_at


def test_updates_are_in_time_order():
    team = generate_demo_activity(NOW)

    for ticket in team.work_items:
        times = [update.at for update in ticket.updates]
        assert times == sorted(times)


def test_some_tickets_have_updates_and_some_do_not():
    team = generate_demo_activity(NOW)

    with_updates = [ticket for ticket in team.work_items if ticket.updates]
    without_updates = [ticket for ticket in team.work_items if not ticket.updates]

    assert with_updates and without_updates


def test_updates_are_the_same_every_time():
    first = generate_demo_activity(NOW)
    second = generate_demo_activity(NOW)

    assert [ticket.updates for ticket in first.work_items] == [ticket.updates for ticket in second.work_items]