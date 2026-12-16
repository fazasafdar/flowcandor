"""Tests for who did what on each sample ticket (sample-data simulation rules)."""

from datetime import datetime, timezone

from app.domain.models import ItemType, WorkStatus
from app.repositories.demo import generate_demo_activity

NOW = datetime(2026, 11, 30, 3, 0, tzinfo=timezone.utc)  # 08:00 in Karachi, after the 05:00 sync

DEVELOPERS = {"demo-dev-1", "demo-dev-2", "demo-dev-3", "demo-dev-4", "demo-dev-5"}
QA_ENGINEERS = {"demo-qa-1", "demo-qa-2"}


def test_every_status_change_says_who_made_it():
    team = generate_demo_activity(NOW)

    for ticket in team.work_items:
        for change in ticket.history:
            assert change.actor_ref in DEVELOPERS | QA_ENGINEERS


def test_status_changes_follow_the_sample_rules():
    team = generate_demo_activity(NOW)

    for ticket in team.work_items:
        for previous, change in ticket.transitions():
            if previous is None:
                assert change.actor_ref == ticket.creator_ref
            elif previous == WorkStatus.IN_QA:
                assert change.actor_ref in QA_ENGINEERS
            else:
                assert change.actor_ref == ticket.assignee_ref


def test_bugs_are_created_by_qa_and_other_tickets_by_developers():
    team = generate_demo_activity(NOW)

    for ticket in team.work_items:
        if ticket.item_type == ItemType.BUG:
            assert ticket.creator_ref in QA_ENGINEERS
        else:
            assert ticket.creator_ref in DEVELOPERS


def test_each_ticket_is_assigned_to_its_owner_by_its_creator_at_creation():
    team = generate_demo_activity(NOW)

    for ticket in team.work_items:
        assert len(ticket.assignment_history) == 1
        assignment = ticket.assignment_history[0]
        assert assignment.at == ticket.created_at
        assert assignment.assignee_ref == ticket.assignee_ref
        assert assignment.actor_ref == ticket.creator_ref


def test_qa_engineers_move_some_tickets_to_done():
    team = generate_demo_activity(NOW)

    qa_done_moves = [
        change
        for ticket in team.work_items
        for change in ticket.history
        if change.status == WorkStatus.DONE and change.actor_ref in QA_ENGINEERS
    ]

    assert len(qa_done_moves) > 0


def test_sample_data_is_the_same_every_time():
    first = generate_demo_activity(NOW)
    second = generate_demo_activity(NOW)

    assert first.work_items == second.work_items