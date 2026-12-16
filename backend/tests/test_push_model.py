"""Tests for the Push record and the team's list of pushes."""

from datetime import date, datetime, timezone

from app.domain.models import DataSourceInfo, Push, TeamActivity

PUSHED = datetime(2026, 11, 20, 11, 5, tzinfo=timezone.utc)


def make_push(**extra):
    values = dict(
        event_id="demo-push-001",
        pushed_at=PUSHED,
        project_key="DEMO",
        branch="main",
        before_sha="a1b2c3",
        after_sha="d4e5f6",
    )
    values.update(extra)
    return Push(**values)


def make_team(**extra):
    values = dict(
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
    )
    values.update(extra)
    return TeamActivity(**values)


def test_push_records_all_its_details():
    push = make_push(pusher_ref="demo-dev-1")

    assert push.event_id == "demo-push-001"
    assert push.pushed_at == PUSHED
    assert push.project_key == "DEMO"
    assert push.branch == "main"
    assert push.before_sha == "a1b2c3"
    assert push.after_sha == "d4e5f6"
    assert push.pusher_ref == "demo-dev-1"


def test_pusher_defaults_to_unknown():
    push = make_push()

    assert push.pusher_ref is None


def test_team_pushes_default_to_empty():
    team = make_team()

    assert team.pushes == ()


def test_team_keeps_pushes_alongside_commits():
    first = make_push(event_id="demo-push-001", pusher_ref="demo-dev-1")
    second = make_push(event_id="demo-push-002", pusher_ref="demo-dev-3")
    team = make_team(pushes=(first, second))

    assert [push.event_id for push in team.pushes] == ["demo-push-001", "demo-push-002"]