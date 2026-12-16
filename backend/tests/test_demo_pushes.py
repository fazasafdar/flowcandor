"""Tests for sample pushes (sample-data simulation rules)."""

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from app.repositories.demo import generate_demo_activity

NOW = datetime(2026, 11, 30, 3, 0, tzinfo=timezone.utc)  # 08:00 in Karachi, after the 05:00 sync

DEVELOPERS = {"demo-dev-1", "demo-dev-2", "demo-dev-3", "demo-dev-4", "demo-dev-5"}
NEW_BRANCH = "0" * 10


def test_one_push_per_person_project_and_local_day():
    team = generate_demo_activity(NOW)
    zone = ZoneInfo(team.timezone)

    commit_groups = {
        (commit.author_ref, commit.project_key, commit.committed_at.astimezone(zone).date())
        for commit in team.commits
    }
    push_groups = {
        (push.pusher_ref, push.project_key, push.pushed_at.astimezone(zone).date())
        for push in team.pushes
    }

    assert len(team.pushes) == len(commit_groups)
    assert push_groups <= commit_groups | {
        (ref, project, day + timedelta(days=1)) for ref, project, day in commit_groups
    }


def test_each_push_carries_a_real_commit_by_the_same_person():
    team = generate_demo_activity(NOW)
    commits_by_sha = {commit.sha: commit for commit in team.commits}

    for push in team.pushes:
        last_commit = commits_by_sha[push.after_sha]
        assert last_commit.author_ref == push.pusher_ref
        assert last_commit.project_key == push.project_key
        assert last_commit.committed_at <= push.pushed_at <= last_commit.committed_at + timedelta(minutes=40)


def test_pushes_are_by_developers_and_never_after_the_sync():
    team = generate_demo_activity(NOW)

    for push in team.pushes:
        assert push.pusher_ref in DEVELOPERS
        assert push.pushed_at < team.last_successful_sync_at


def test_each_branch_continues_from_its_previous_push():
    team = generate_demo_activity(NOW)
    last_seen: dict[str, str] = {}

    for push in team.pushes:
        assert push.before_sha == last_seen.get(push.branch, NEW_BRANCH)
        last_seen[push.branch] = push.after_sha


def test_event_ids_are_unique_and_in_time_order():
    team = generate_demo_activity(NOW)

    assert [push.event_id for push in team.pushes] == [
        f"demo-push-{number}" for number in range(1, len(team.pushes) + 1)
    ]
    times = [push.pushed_at for push in team.pushes]
    assert times == sorted(times)


def test_pushes_are_the_same_every_time():
    first = generate_demo_activity(NOW)
    second = generate_demo_activity(NOW)

    assert first.pushes == second.pushes