"""Tests for the fictional people in the sample data."""

from datetime import datetime, timezone

from app.domain.models import PersonStatus
from app.repositories.demo import generate_demo_activity

NOW = datetime(2026, 11, 30, 3, 0, tzinfo=timezone.utc)  # 08:00 in Karachi, after the 05:00 sync


def test_sample_team_has_five_developers_and_two_qa_engineers():
    team = generate_demo_activity(NOW)

    refs = {person.ref for person in team.people}

    assert refs == {
        "demo-dev-1", "demo-dev-2", "demo-dev-3", "demo-dev-4", "demo-dev-5",
        "demo-qa-1", "demo-qa-2",
    }


def test_every_sample_person_is_confirmed_and_clearly_fictional():
    team = generate_demo_activity(NOW)

    for person in team.people:
        assert person.status == PersonStatus.CONFIRMED
        assert person.ref.startswith("demo-")
        assert person.display_name.startswith("Demo ")


def test_selector_lists_everyone_sorted_by_name():
    team = generate_demo_activity(NOW)

    names = [person.display_name for person in team.selectable_people()]

    assert names == [
        "Demo Developer 1", "Demo Developer 2", "Demo Developer 3", "Demo Developer 4", "Demo Developer 5",
        "Demo QA 1", "Demo QA 2",
    ]


def test_all_activity_points_to_a_known_person():
    team = generate_demo_activity(NOW)
    known = {person.ref for person in team.people}

    used = {item.assignee_ref for item in team.work_items}
    used |= {pull_request.author_ref for pull_request in team.pull_requests}
    used |= {commit.author_ref for commit in team.commits}

    assert used <= known