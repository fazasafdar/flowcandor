"""Small hand-built datasets with known answers (no generated data, no external services)."""

from __future__ import annotations

from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from app.domain.models import (
    Commit,
    DataSourceInfo,
    ItemType,
    Project,
    PullRequest,
    StatusChange,
    TeamActivity,
    WorkItem,
    WorkStatus,
)

KARACHI = ZoneInfo("Asia/Karachi")  # UTC+5, no daylight saving
SECRET_PERSON = "person-ref-must-not-leak"
S = WorkStatus


def local(month: int, day: int, hour: int, minute: int = 0) -> datetime:
    """A November 2026 wall-clock time in Asia/Karachi, returned as UTC."""
    return datetime(2026, month, day, hour, minute, tzinfo=KARACHI).astimezone(timezone.utc)


def item(key: str, project: str, item_type: ItemType, changes: list[tuple[datetime, WorkStatus]]) -> WorkItem:
    return WorkItem(
        key=key,
        title=f"Title of {key}",
        project_key=project,
        item_type=item_type,
        created_at=changes[0][0],
        history=tuple(StatusChange(at, status) for at, status in changes),
        assignee_ref=SECRET_PERSON,
    )


def known_activity() -> TeamActivity:
    """Fixture used by the overview tests. Expected values are worked out in test_overview_service.py."""
    work_items = (
        item("T-1", "P1", ItemType.STORY, [
            (local(11, 2, 10), S.TO_DO), (local(11, 3, 10), S.IN_PROGRESS), (local(11, 4, 10), S.IN_REVIEW),
            (local(11, 5, 10), S.IN_QA), (local(11, 6, 10), S.DONE),
        ]),
        item("T-2", "P1", ItemType.BUG, [
            (local(11, 4, 23, 30), S.TO_DO), (local(11, 5, 9), S.IN_PROGRESS), (local(11, 6, 9), S.BLOCKED),
        ]),
        item("T-3", "P2", ItemType.TASK, [
            (local(11, 3, 10), S.TO_DO), (local(11, 4, 10), S.IN_PROGRESS), (local(11, 5, 10), S.IN_REVIEW),
            (local(11, 5, 15), S.IN_QA), (local(11, 6, 10), S.IN_PROGRESS), (local(11, 6, 15), S.IN_REVIEW),
            (local(11, 7, 10), S.IN_QA), (local(11, 7, 12), S.IN_PROGRESS), (local(11, 8, 10), S.IN_QA),
        ]),
        item("T-4", "P2", ItemType.STORY, [(local(11, 9, 12), S.TO_DO)]),
    )
    pull_requests = (
        PullRequest(1, "PR one", "P1", local(11, 4, 10), local(11, 4, 16), local(11, 5, 10), SECRET_PERSON),
        PullRequest(2, "PR two", "P2", local(11, 5, 10), None, None, SECRET_PERSON),
        PullRequest(3, "PR three", "P2", local(11, 6, 15), local(11, 7, 1), None, SECRET_PERSON),
    )
    commits = (
        Commit("a1", "P1", local(11, 3, 11), SECRET_PERSON),
        Commit("a2", "P1", local(11, 4, 23, 50), SECRET_PERSON),  # local 4 Nov; UTC 4 Nov
        Commit("a3", "P1", local(11, 5, 0, 10), SECRET_PERSON),  # local 5 Nov; UTC still 4 Nov
    )
    return TeamActivity(
        organization_name="Test Org",
        team_id="team-test",
        team_name="Test Team",
        timezone="Asia/Karachi",
        connected_on=date(2026, 11, 1),
        last_successful_sync_at=local(11, 10, 5),
        data_source=DataSourceInfo(kind="demo", label="Sample data", disclaimer="Test fixture."),
        projects=(
            Project("P1", "Project One", date(2026, 11, 8)),
            Project("P2", "Project Two", date(2026, 11, 20)),
            Project("P3", "Project Three", None),
        ),
        work_items=work_items,
        pull_requests=pull_requests,
        commits=commits,
    )
