"""Tests for the team's list of people, the CEO's selector and the admin's review list."""

from datetime import date, datetime, timezone

import pytest

from app.domain.models import DataSourceInfo, Person, PersonStatus, TeamActivity


def make_team(people=()):
    return TeamActivity(
        organization_name="Demo Organization",
        team_id="demo-team",
        team_name="Demo Team",
        timezone="Asia/Karachi",
        connected_on=date(2026, 11, 1),
        last_successful_sync_at=datetime(2026, 11, 30, 0, 0, tzinfo=timezone.utc),
        data_source=DataSourceInfo(kind="demo", label="Sample data", disclaimer="Fictional sample data."),
        projects=(),
        work_items=(),
        pull_requests=(),
        commits=(),
        people=people,
    )


def test_people_default_to_empty():
    team = make_team()

    assert team.people == ()
    assert team.selectable_people() == ()
    assert team.people_needing_review() == ()


def test_selector_shows_only_confirmed_people_sorted_by_name():
    team = make_team(
        people=(
            Person(ref="demo-qa-1", display_name="Demo QA 1", status=PersonStatus.CONFIRMED),
            Person(ref="demo-dev-2", display_name="Demo Developer 2", status=PersonStatus.PENDING),
            Person(ref="demo-dev-1", display_name="demo developer 1", status=PersonStatus.CONFIRMED),
            Person(ref="demo-dev-3", display_name="Demo Developer 3", status=PersonStatus.REMOVED),
        ),
    )

    names = [person.display_name for person in team.selectable_people()]

    assert names == ["demo developer 1", "Demo QA 1"]


def test_review_list_shows_only_pending_people():
    team = make_team(
        people=(
            Person(ref="demo-dev-2", display_name="Demo Developer 2", status=PersonStatus.PENDING),
            Person(ref="demo-dev-3", display_name="Demo Developer 3", status=PersonStatus.REMOVED),
            Person(ref="demo-qa-1", display_name="Demo QA 1", status=PersonStatus.CONFIRMED),
        ),
    )

    refs = [person.ref for person in team.people_needing_review()]

    assert refs == ["demo-dev-2"]


def test_same_person_ref_twice_is_rejected():
    with pytest.raises(ValueError, match="same person ref more than once"):
        make_team(
            people=(
                Person(ref="demo-dev-1", display_name="Demo Developer 1"),
                Person(ref="demo-dev-1", display_name="Another name"),
            ),
        )