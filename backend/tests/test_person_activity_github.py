"""Tests for turning commits and pushes into one person's activity records."""

from datetime import date, datetime, timezone
from app.domain.models import Commit, DataSourceInfo, PullRequest, Push, Review, ReviewResult, TeamActivity
from app.services.person_activity import (
    PART_AUTHOR,
    PART_MERGED,
    PART_PUSHED,
    PART_REVIEWER,
    RecordKind,
    build_records,
)

EARLY = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)
LATE = datetime(2026, 12, 3, 16, 30, tzinfo=timezone.utc)
SHA_A = "a1b2c3d4e5f60718293a4b5c6d7e8f9012345678"
SHA_B = "b2c3d4e5f60718293a4b5c6d7e8f901234567890"


def make_activity(**changes) -> TeamActivity:
    """A small sample team with no activity. Pass keyword arguments to add commits, pushes and so on."""
    values = {
        "organization_name": "Sample Organization",
        "team_id": "demo-team",
        "team_name": "Sample Product Team",
        "timezone": "Asia/Karachi",
        "connected_on": date(2026, 5, 21),
        "last_successful_sync_at": datetime(2026, 12, 7, 0, 0, tzinfo=timezone.utc),
        "data_source": DataSourceInfo(kind="demo", label="Sample data", disclaimer="Sample data only."),
        "projects": (),
        "work_items": (),
        "pull_requests": (),
        "commits": (),
    }
    values.update(changes)
    return TeamActivity(**values)


def test_a_commit_appears_only_for_its_author():
    commit = Commit(sha=SHA_A, project_key="DEMO", committed_at=EARLY, author_ref="demo-dev-1")
    activity = make_activity(commits=(commit,))

    records = build_records(activity, "demo-dev-1")

    assert len(records) == 1
    assert records[0].kind == RecordKind.COMMIT
    assert records[0].reference == "a1b2c3d"
    assert records[0].parts == (PART_AUTHOR,)
    assert build_records(activity, "demo-dev-2") == []


def test_a_commit_with_an_unknown_author_appears_for_nobody():
    commit = Commit(sha=SHA_A, project_key="DEMO", committed_at=EARLY, author_ref=None)
    activity = make_activity(commits=(commit,))

    assert build_records(activity, "demo-dev-1") == []


def test_a_push_appears_for_the_pusher_with_its_branch():
    push = Push(
        event_id="demo-push-1",
        pushed_at=EARLY,
        project_key="DEMO",
        branch="main",
        before_sha=SHA_A,
        after_sha=SHA_B,
        pusher_ref="demo-dev-1",
    )
    activity = make_activity(pushes=(push,))

    records = build_records(activity, "demo-dev-1")

    assert len(records) == 1
    assert records[0].kind == RecordKind.PUSH
    assert records[0].reference == "b2c3d4e"
    assert records[0].title == "Pushed to main"
    assert records[0].parts == (PART_PUSHED,)


def test_records_are_newest_first():
    older = Commit(sha=SHA_A, project_key="DEMO", committed_at=EARLY, author_ref="demo-dev-1")
    newer = Commit(sha=SHA_B, project_key="DEMO", committed_at=LATE, author_ref="demo-dev-1")
    activity = make_activity(commits=(older, newer))

    records = build_records(activity, "demo-dev-1")

    assert [record.occurred_at for record in records] == [LATE, EARLY]


def test_same_moment_order_is_always_the_same():
    first = Commit(sha=SHA_A, project_key="DEMO", committed_at=EARLY, author_ref="demo-dev-1")
    second = Commit(sha=SHA_B, project_key="DEMO", committed_at=EARLY, author_ref="demo-dev-1")

    in_one_order = build_records(make_activity(commits=(first, second)), "demo-dev-1")
    in_other_order = build_records(make_activity(commits=(second, first)), "demo-dev-1")

    assert in_one_order == in_other_order
def make_pull_request(**changes) -> PullRequest:
    """A sample pull request by demo-dev-1. Pass keyword arguments to change any field."""
    values = {
        "number": 576,
        "title": "Payment step: address validation",
        "project_key": "DEMO",
        "opened_at": EARLY,
        "first_review_at": None,
        "merged_at": None,
        "author_ref": "demo-dev-1",
    }
    values.update(changes)
    return PullRequest(**values)


def kinds_for(activity: TeamActivity, person_ref: str) -> list[RecordKind]:
    return [record.kind for record in build_records(activity, person_ref)]


def test_an_opened_pull_request_appears_only_for_its_author():
    activity = make_activity(pull_requests=(make_pull_request(),))

    records = build_records(activity, "demo-dev-1")

    assert kinds_for(activity, "demo-dev-1") == [RecordKind.PR_OPENED]
    assert records[0].reference == "#576"
    assert records[0].parts == (PART_AUTHOR,)
    assert build_records(activity, "demo-dev-2") == []


def test_a_merge_by_someone_else_appears_on_both_profiles_with_each_part():
    pull_request = make_pull_request(merged_at=LATE, merged_by_ref="demo-dev-2")
    activity = make_activity(pull_requests=(pull_request,))

    author_merge = [r for r in build_records(activity, "demo-dev-1") if r.kind == RecordKind.PR_MERGED]
    merger_merge = [r for r in build_records(activity, "demo-dev-2") if r.kind == RecordKind.PR_MERGED]

    assert [r.parts for r in author_merge] == [(PART_AUTHOR,)]
    assert [r.parts for r in merger_merge] == [(PART_MERGED,)]


def test_merging_your_own_pull_request_is_one_record_with_both_parts():
    pull_request = make_pull_request(merged_at=LATE, merged_by_ref="demo-dev-1")
    activity = make_activity(pull_requests=(pull_request,))

    merges = [r for r in build_records(activity, "demo-dev-1") if r.kind == RecordKind.PR_MERGED]

    assert len(merges) == 1
    assert merges[0].parts == (PART_AUTHOR, PART_MERGED)
    assert merges[0].person_part == "author, merged"


def test_an_unmerged_pull_request_has_no_merge_record():
    activity = make_activity(pull_requests=(make_pull_request(),))

    assert RecordKind.PR_MERGED not in kinds_for(activity, "demo-dev-1")


def test_each_review_is_its_own_record_with_its_result():
    reviews = (
        Review(submitted_at=EARLY, result=ReviewResult.CHANGES_REQUESTED, reviewer_ref="demo-dev-2"),
        Review(submitted_at=LATE, result=ReviewResult.APPROVED, reviewer_ref="demo-dev-2"),
    )
    activity = make_activity(pull_requests=(make_pull_request(reviews=reviews),))

    records = build_records(activity, "demo-dev-2")

    assert [r.status for r in records] == ["Approved", "Changes requested"]  # newest first
    assert all(r.parts == (PART_REVIEWER,) for r in records)    