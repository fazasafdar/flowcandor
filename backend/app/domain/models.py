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
    """One change in a ticket's status history.

    ``actor_ref`` is the ``Person.ref`` of whoever made the change (for example, a QA tester moving a ticket to
    Done). ``None`` means the source did not say who made it (for example, an automation rule); it is shown as
    unknown, never guessed.
    """

    at: datetime
    status: WorkStatus
    actor_ref: str | None = None


@dataclass(frozen=True)
class AssigneeChange:
    """One change in who a ticket is assigned to.

    ``assignee_ref`` is the ``Person.ref`` the ticket was assigned to from ``at`` onwards; ``None`` means the
    ticket became unassigned. ``actor_ref`` is whoever made the change (``None`` if the source did not say).
    """

    at: datetime
    assignee_ref: str | None
    actor_ref: str | None = None


@dataclass(frozen=True)
class TicketUpdate:
    """A change to a ticket field other than status or assignee (for example, priority or description).

    Only the field's *name* is recorded, never its old or new contents. Status and assignee changes are kept in
    ``WorkItem.history`` and ``WorkItem.assignment_history`` instead.
    """

    at: datetime
    field: str
    actor_ref: str | None = None


@dataclass(frozen=True)
class WorkItem:
    """A ticket (e.g. a Jira issue). ``history`` is chronological and starts with the creation status.

    ``assignee_ref`` is the person the ticket is currently assigned to. ``creator_ref`` is the person who created
    it. Both hold a ``Person.ref``; ``None`` means the source did not say, and is shown as unknown.
    """

    key: str
    title: str
    project_key: str
    item_type: ItemType
    created_at: datetime
    history: tuple[StatusChange, ...]
    assignee_ref: str | None = None
    creator_ref: str | None = None
    assignment_history: tuple[AssigneeChange, ...] = ()
    updates: tuple[TicketUpdate, ...] = ()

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

    def assignee_as_of(self, moment: datetime) -> str | None:
        """Who the ticket was assigned to at ``moment``, from the assignment history.

        Changes made at exactly ``moment`` count, so the assignee at the instant a ticket reached Done includes a
        reassignment made at that same instant. Returns ``None`` if the ticket was unassigned or the history does
        not cover ``moment``; the current ``assignee_ref`` is never used as a guess.
        """
        current: str | None = None
        for change in self.assignment_history:
            if change.at > moment:
                break
            current = change.assignee_ref
        return current


class ReviewResult(str, Enum):
    """The outcome a reviewer gave on a pull request, as reported by GitHub."""

    APPROVED = "approved"
    CHANGES_REQUESTED = "changes_requested"
    COMMENTED = "commented"
    DISMISSED = "dismissed"  # a review that was later cancelled


@dataclass(frozen=True)
class Review:
    """One submitted review on a pull request.

    ``reviewer_ref`` is the ``Person.ref`` of the reviewer; ``None`` means the source did not say who it was.
    Only the outcome is recorded, never the text of review comments.
    """

    submitted_at: datetime
    result: ReviewResult
    reviewer_ref: str | None = None


@dataclass(frozen=True)
class ReviewRequest:
    """One request on GitHub asking a person to review a pull request.

    ``reviewer_ref`` is the ``Person.ref`` of the person asked to review; ``requested_by_ref`` is the
    ``Person.ref`` of the person who asked. ``None`` means the source did not say who it was.
    A person can be asked more than once on the same pull request; every request is kept as a fact.
    """

    requested_at: datetime
    reviewer_ref: str | None = None
    requested_by_ref: str | None = None


@dataclass(frozen=True)
class PullRequest:
    number: int
    title: str
    project_key: str
    opened_at: datetime
    first_review_at: datetime | None
    merged_at: datetime | None
    author_ref: str | None = None
    reviews: tuple[Review, ...] = ()
    merged_by_ref: str | None = None
    is_draft: bool = False  # NEW: is it a draft right now (as of the last sync)?
    ready_for_review_at: datetime | None = None  # NEW: when it left draft; None = never a draft
    review_requests: tuple[ReviewRequest, ...] = ()  # NEW: every request, as a fact

    def __post_init__(self) -> None:
        if self.merged_by_ref is not None and self.merged_at is None:
            raise ValueError(f"Pull request {self.number} has a merger but no merge time.")
        # NEW: a pull request cannot become ready for review before it exists.
        if self.ready_for_review_at is not None and self.ready_for_review_at < self.opened_at:
            raise ValueError(
                f"Pull request {self.number} became ready for review before it was opened."
            )

    def is_open_at(self, moment: datetime) -> bool:
        return self.opened_at < moment and (self.merged_at is None or self.merged_at >= moment)

    def awaiting_first_review_at(self, moment: datetime) -> bool:
        return self.is_open_at(moment) and (self.first_review_at is None or self.first_review_at >= moment)

    # NEW
    def review_wait_started_at(self) -> datetime | None:
        """When this pull request started waiting for a first review.

        ``None`` while it is a draft, because a draft is not waiting for anyone.
        """
        if self.is_draft:
            return None
        if self.ready_for_review_at is not None:
            return self.ready_for_review_at
        return self.opened_at


@dataclass(frozen=True)
class Commit:
    sha: str
    project_key: str
    committed_at: datetime
    author_ref: str | None = None


@dataclass(frozen=True)
class Push:
    """One push to GitHub: a developer uploading commits to a branch.

    ``event_id`` is GitHub's own identifier, so re-running a sync never stores the same push twice.
    ``before_sha`` and ``after_sha`` identify the commits the push moved the branch between; GitHub no longer
    includes a commit count in push events, so counts are looked up separately. ``pusher_ref`` is the
    ``Person.ref`` of whoever pushed (``None`` if the source did not say).
    """

    event_id: str
    pushed_at: datetime
    project_key: str
    branch: str
    before_sha: str
    after_sha: str
    pusher_ref: str | None = None


@dataclass(frozen=True)
class Project:
    key: str
    name: str
    target_date: date | None


class PersonStatus(str, Enum):
    """Where a person stands with the admin. Only CONFIRMED people appear in the CEO's selector."""

    PENDING = "pending"  # discovered by a sync; waiting for the admin to decide
    CONFIRMED = "confirmed"  # confirmed by the admin as a team member
    REMOVED = "removed"  # hidden by the admin; history is kept and this can be undone


@dataclass(frozen=True)
class Person:
    """A person whose GitHub and Jira activity can be shown on an individual profile.

    ``ref`` is FlowCandor's own stable identifier. Activity records (``author_ref``, ``assignee_ref`` and
    similar fields) point to it. Newly discovered people start as PENDING and are shown to the admin for
    review. Removing a person only hides them (REMOVED); their activity records are never deleted.
    """

    ref: str
    display_name: str
    status: PersonStatus = PersonStatus.PENDING

    @property
    def appears_in_selector(self) -> bool:
        """True only for people the admin has confirmed."""
        return self.status == PersonStatus.CONFIRMED

    @property
    def needs_admin_review(self) -> bool:
        """True for newly discovered people the admin has not decided on yet."""
        return self.status == PersonStatus.PENDING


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
    pushes: tuple[Push, ...] = ()
    people: tuple[Person, ...] = ()

    def __post_init__(self) -> None:
        refs = [person.ref for person in self.people]
        if len(refs) != len(set(refs)):
            raise ValueError(f"Team {self.team_id} lists the same person ref more than once.")

    def selectable_people(self) -> tuple[Person, ...]:
        """Confirmed people for the CEO's selector, sorted by name (never by activity)."""
        confirmed = [person for person in self.people if person.appears_in_selector]
        return tuple(sorted(confirmed, key=lambda person: person.display_name.casefold()))

    def people_needing_review(self) -> tuple[Person, ...]:
        """Newly discovered people for the admin to review, sorted by name (never by activity)."""
        pending = [person for person in self.people if person.needs_admin_review]
        return tuple(sorted(pending, key=lambda person: person.display_name.casefold()))