"""Source-agnostic activity model used by every FlowCandor service.

The shapes follow the common schema in the PRD (team -> person -> source tool -> activity type ->
timestamp -> metric). Real GitHub and Jira repositories will produce these same objects, so services and
the API do not depend on where the data came from.

Rules:
- Every datetime is timezone-aware UTC. Conversion to the organization's reporting timezone happens only
  when computing reporting windows and when displaying values.
- ``WorkStatus`` is a normalized status *category*. Real Jira statuses are mapped to these categories per
  team at onboarding (configurable QA/Done mapping); nothing here is a hard-coded Jira workflow.
- Person references (``assignee_ref``, ``author_ref``) exist for future factual developer profiles. The
  team-level Overview never exposes them.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum
from typing import Iterator, Literal


class WorkStatus(str, Enum):
    TO_DO = "to_do"
    IN_PROGRESS = "in_progress"
    IN_REVIEW = "in_review"
    IN_QA = "in_qa"
    BLOCKED = "blocked"
    DONE = "done"


STATUS_LABELS: dict[WorkStatus, str] = {
    WorkStatus.TO_DO: "To do",
    WorkStatus.IN_PROGRESS: "In progress",
    WorkStatus.IN_REVIEW: "In code review",
    WorkStatus.IN_QA: "In QA",
    WorkStatus.BLOCKED: "Blocked",
    WorkStatus.DONE: "Done",
}

#: Open statuses in the order they are presented (most urgent first).
OPEN_STATUSES: tuple[WorkStatus, ...] = (
    WorkStatus.BLOCKED,
    WorkStatus.IN_QA,
    WorkStatus.IN_REVIEW,
    WorkStatus.IN_PROGRESS,
    WorkStatus.TO_DO,
)

#: Statuses that count as active work in progress.
WORK_IN_PROGRESS_STATUSES: tuple[WorkStatus, ...] = (
    WorkStatus.IN_PROGRESS,
    WorkStatus.IN_REVIEW,
    WorkStatus.IN_QA,
)


class ItemType(str, Enum):
    STORY = "story"
    BUG = "bug"
    TASK = "task"


ITEM_TYPE_LABELS: dict[ItemType, str] = {
    ItemType.STORY: "Stories",
    ItemType.BUG: "Bugs",
    ItemType.TASK: "Tasks",
}


@dataclass(frozen=True)
class StatusChange:
    at: datetime
    status: WorkStatus


@dataclass(frozen=True)
class WorkItem:
    """A ticket (e.g. a Jira issue). ``history`` is chronological and starts with the creation status."""

    key: str
    title: str
    project_key: str
    item_type: ItemType
    created_at: datetime
    history: tuple[StatusChange, ...]
    assignee_ref: str | None = None

    def transitions(self) -> Iterator[tuple[WorkStatus | None, StatusChange]]:
        """Yield ``(previous_status, change)`` for every change in the history."""
        previous: WorkStatus | None = None
        for change in self.history:
            yield previous, change
            previous = change.status

    def status_as_of(self, moment: datetime) -> WorkStatus | None:
        """Status after all changes strictly before ``moment``; ``None`` if the item did not exist yet."""
        current: WorkStatus | None = None
        for change in self.history:
            if change.at >= moment:
                break
            current = change.status
        return current

    def status_since(self, moment: datetime) -> datetime | None:
        """When the status held at ``moment`` began."""
        since: datetime | None = None
        current: WorkStatus | None = None
        for change in self.history:
            if change.at >= moment:
                break
            if change.status != current:
                since = change.at
                current = change.status
        return since

    def qa_returns_before(self, moment: datetime) -> int:
        """Number of times the item left QA without being completed, before ``moment``."""
        returns = 0
        for previous, change in self.transitions():
            if change.at >= moment:
                break
            if previous == WorkStatus.IN_QA and change.status not in (WorkStatus.DONE, WorkStatus.IN_QA):
                returns += 1
        return returns


@dataclass(frozen=True)
class PullRequest:
    number: int
    title: str
    project_key: str
    opened_at: datetime
    first_review_at: datetime | None
    merged_at: datetime | None
    author_ref: str | None = None

    def is_open_at(self, moment: datetime) -> bool:
        return self.opened_at < moment and (self.merged_at is None or self.merged_at >= moment)

    def awaiting_first_review_at(self, moment: datetime) -> bool:
        return self.is_open_at(moment) and (self.first_review_at is None or self.first_review_at >= moment)


@dataclass(frozen=True)
class Commit:
    sha: str
    project_key: str
    committed_at: datetime
    author_ref: str | None = None


@dataclass(frozen=True)
class Project:
    key: str
    name: str
    target_date: date | None


@dataclass(frozen=True)
class DataSourceInfo:
    """Where the data came from. ``kind == "demo"`` must always be shown to the viewer."""

    kind: Literal["demo", "live"]
    label: str
    disclaimer: str


@dataclass(frozen=True)
class TeamActivity:
    """Everything the Overview needs for one team, complete up to ``last_successful_sync_at``."""

    organization_name: str
    team_id: str
    team_name: str
    timezone: str  # IANA identifier of the organization's reporting timezone
    connected_on: date  # date of connection, in the reporting timezone; history starts here
    last_successful_sync_at: datetime  # UTC
    data_source: DataSourceInfo
    projects: tuple[Project, ...]
    work_items: tuple[WorkItem, ...]
    pull_requests: tuple[PullRequest, ...]
    commits: tuple[Commit, ...]
