"""One person's activity records: the evidence behind every number on the People page.

Approved rules (CLAUDE.md, "Activity records"):
- One record per event per person. If a person had several parts in one event, the parts are combined on
  one record (for example "assigned, completed, moved to Done").
- Every summary number is counted from these records, never separately.
- Only GitHub and Jira facts are used. Slack is never used for individual reporting.
"""

from __future__ import annotations
import math

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Iterator, Literal
from app.domain.models import (
    OPEN_STATUSES,
    STATUS_LABELS,
    WORK_IN_PROGRESS_STATUSES,
    ReviewResult,
    TeamActivity,
    WorkStatus,
)
from app.services.reporting_window import ReportingWindow

# The fixed parts that summary counts look for. Using names instead of typed text prevents typing mistakes.
PART_AUTHOR = "author"
PART_MERGED = "merged"
PART_ASSIGNED = "assigned"
PART_COMPLETED = "completed"
PART_PUSHED = "pushed"
PART_REVIEWER = "reviewer"
PART_CREATED = "created"
PART_REASSIGNED = "reassigned"
MOVED_TO_PREFIX = "moved to "  # the part for the person who made a status change: "moved to Done"


def moved_to_part(status: WorkStatus) -> str:
    """The part for the person who moved a ticket, for example "moved to In QA"."""
    return f"{MOVED_TO_PREFIX}{STATUS_LABELS[status]}"

REVIEW_RESULT_LABELS: dict[ReviewResult, str] = {
    ReviewResult.APPROVED: "Approved",
    ReviewResult.CHANGES_REQUESTED: "Changes requested",
    ReviewResult.COMMENTED: "Commented",
    ReviewResult.DISMISSED: "Dismissed",
}
SHORT_SHA_LENGTH = 7  # commit IDs are shown shortened, the way GitHub shows them
PAGE_SIZE = 50  # approved 2026-12-01

class RecordKind(str, Enum):
    """What happened. A fixed list, so every count is exact."""

    COMMIT = "commit"
    PUSH = "push"
    PR_OPENED = "pr_opened"
    PR_MERGED = "pr_merged"
    PR_REVIEW = "pr_review"
    TICKET_CREATED = "ticket_created"
    TICKET_STATUS_CHANGED = "ticket_status_changed"
    TICKET_REASSIGNED = "ticket_reassigned"
    TICKET_FIELD_UPDATED = "ticket_field_updated"


@dataclass(frozen=True)
class ActivityRecord:
    """One event, as seen from one person's profile."""

    occurred_at: datetime  # UTC
    kind: RecordKind
    reference: str  # commit ID, "#576" or "DEMO-408"
    title: str
    project_key: str
    parts: tuple[str, ...]  # this person's parts, for example ("assigned", "completed")
    status: str | None = None  # display label, for example "Done" or "Approved"
    from_status: WorkStatus | None = None  # status changes only: the status before
    to_status: WorkStatus | None = None  # status changes only: the status after

    def __post_init__(self) -> None:
        if not self.parts:
            raise ValueError(f"Record {self.reference} must say what this person's part was.")

    @property
    def source(self) -> Literal["github", "jira"]:
        """Worked out from the kind, so a record can never claim the wrong source."""
        return "jira" if self.kind.value.startswith("ticket_") else "github"

    @property
    def person_part(self) -> str:
        """The parts as one label for display, for example "assigned, completed"."""
        return ", ".join(self.parts)

def build_records(activity: TeamActivity, person_ref: str) -> list[ActivityRecord]:
    """Every activity record for one person, newest first.

    Ties (two events at the same moment) are broken by kind and reference, so the order is always the same.
    That keeps pages stable: a record never jumps between page 1 and page 2.
    """
    records = [
        *_commit_records(activity, person_ref),
        *_push_records(activity, person_ref),
        *_pull_request_records(activity, person_ref),
        *_ticket_records(activity, person_ref),
        *_status_change_records(activity, person_ref),
    ]
    return sorted(
        records,
        key=lambda record: (record.occurred_at, record.kind.value, record.reference),
        reverse=True,
    )


def _commit_records(activity: TeamActivity, person_ref: str) -> Iterator[ActivityRecord]:
    for commit in activity.commits:
        if commit.author_ref == person_ref:
            yield ActivityRecord(
                occurred_at=commit.committed_at,
                kind=RecordKind.COMMIT,
                reference=commit.sha[:SHORT_SHA_LENGTH],
                title="Commit",
                project_key=commit.project_key,
                parts=(PART_AUTHOR,),
            )


def _push_records(activity: TeamActivity, person_ref: str) -> Iterator[ActivityRecord]:
    for push in activity.pushes:
        if push.pusher_ref == person_ref:
            yield ActivityRecord(
                occurred_at=push.pushed_at,
                kind=RecordKind.PUSH,
                reference=push.after_sha[:SHORT_SHA_LENGTH],
                title=f"Pushed to {push.branch}",
                project_key=push.project_key,
                parts=(PART_PUSHED,),
            )


def _pull_request_records(activity: TeamActivity, person_ref: str) -> Iterator[ActivityRecord]:
    for pull_request in activity.pull_requests:
        reference = f"#{pull_request.number}"

        # Opened: appears for the author.
        if pull_request.author_ref == person_ref:
            yield ActivityRecord(
                occurred_at=pull_request.opened_at,
                kind=RecordKind.PR_OPENED,
                reference=reference,
                title=pull_request.title,
                project_key=pull_request.project_key,
                parts=(PART_AUTHOR,),
            )

        # Merged: appears for the author and for the person who merged it. If one person did both,
        # it is one record with both parts.
        if pull_request.merged_at is not None:
            parts: list[str] = []
            if pull_request.author_ref == person_ref:
                parts.append(PART_AUTHOR)
            if pull_request.merged_by_ref == person_ref:
                parts.append(PART_MERGED)
            if parts:
                yield ActivityRecord(
                    occurred_at=pull_request.merged_at,
                    kind=RecordKind.PR_MERGED,
                    reference=reference,
                    title=pull_request.title,
                    project_key=pull_request.project_key,
                    parts=tuple(parts),
                    status="Merged",
                )

        # Reviews: one record per review this person submitted.
        for review in pull_request.reviews:
            if review.reviewer_ref == person_ref:
                yield ActivityRecord(
                    occurred_at=review.submitted_at,
                    kind=RecordKind.PR_REVIEW,
                    reference=reference,
                    title=pull_request.title,
                    project_key=pull_request.project_key,
                    parts=(PART_REVIEWER,),
                    status=REVIEW_RESULT_LABELS[review.result],
                )
def _ticket_records(activity: TeamActivity, person_ref: str) -> Iterator[ActivityRecord]:
    for item in activity.work_items:
        # Created: appears for the person who created the ticket, with the status it started in.
        if item.creator_ref == person_ref:
            yield ActivityRecord(
                occurred_at=item.created_at,
                kind=RecordKind.TICKET_CREATED,
                reference=item.key,
                title=item.title,
                project_key=item.project_key,
                parts=(PART_CREATED,),
                status=STATUS_LABELS[item.history[0].status] if item.history else None,
            )

        # Reassigned: appears for the person who changed the assignee. An assignment made at the
        # moment of creation is part of creating the ticket, not a reassignment.
        for change in item.assignment_history:
            if change.actor_ref == person_ref and change.at != item.created_at:
                yield ActivityRecord(
                    occurred_at=change.at,
                    kind=RecordKind.TICKET_REASSIGNED,
                    reference=item.key,
                    title=item.title,
                    project_key=item.project_key,
                    parts=(PART_REASSIGNED,),
                )

        # Field updated: appears for the person who changed the field. Only the field's name is known,
        # never its contents.
        for update in item.updates:
            if update.actor_ref == person_ref:
                yield ActivityRecord(
                    occurred_at=update.at,
                    kind=RecordKind.TICKET_FIELD_UPDATED,
                    reference=item.key,
                    title=item.title,
                    project_key=item.project_key,
                    parts=(f"updated {update.field}",),
                )
def _status_change_records(activity: TeamActivity, person_ref: str) -> Iterator[ActivityRecord]:
    for item in activity.work_items:
        for previous, change in item.transitions():
            # The first entry is the ticket's creation, and a "change" to the same status is not a move.
            if previous is None or previous == change.status:
                continue

            parts: list[str] = []
            # Completion credit goes to whoever the ticket was assigned to at the moment it reached Done.
            if change.status == WorkStatus.DONE and item.assignee_as_of(change.at) == person_ref:
                parts.extend((PART_ASSIGNED, PART_COMPLETED))
            # The person who made the change.
            if change.actor_ref == person_ref:
                parts.append(moved_to_part(change.status))

            if parts:
                yield ActivityRecord(
                    occurred_at=change.at,
                    kind=RecordKind.TICKET_STATUS_CHANGED,
                    reference=item.key,
                    title=item.title,
                    project_key=item.project_key,
                    parts=tuple(parts),
                    status=STATUS_LABELS[change.status],
                    from_status=previous,
                    to_status=change.status,
                )
@dataclass(frozen=True)
class ActivitySummary:
    """The numbers for one person and one period, all counted from the same records that are shown."""

    commits: int
    pushes: int
    prs_opened: int
    prs_merged_as_author: int
    prs_merged_for_others: int
    reviews_submitted: int
    tickets_created: int
    tickets_completed: int
    tickets_updated: int
    qa_actions: int


def records_in_window(records: list[ActivityRecord], window: ReportingWindow) -> list[ActivityRecord]:
    """The records inside the window: from its start (included) up to its end (not included)."""
    return [record for record in records if window.start_utc <= record.occurred_at < window.end_utc]


def summarize(records: list[ActivityRecord]) -> ActivitySummary:
    """Count the summary numbers from the given records, using the approved counting rules."""

    def of_kind(*kinds: RecordKind) -> list[ActivityRecord]:
        return [record for record in records if record.kind in kinds]

    merges = of_kind(RecordKind.PR_MERGED)
    status_changes = of_kind(RecordKind.TICKET_STATUS_CHANGED)

    # Different tickets this person changed: a ticket counts once, however many changes.
    updated_tickets = {record.reference for record in status_changes if _moved_by_person(record)}
    updated_tickets |= {
        record.reference
        for record in of_kind(RecordKind.TICKET_REASSIGNED, RecordKind.TICKET_FIELD_UPDATED)
    }

    return ActivitySummary(
        commits=len(of_kind(RecordKind.COMMIT)),
        pushes=len(of_kind(RecordKind.PUSH)),
        prs_opened=len(of_kind(RecordKind.PR_OPENED)),
        prs_merged_as_author=len([record for record in merges if PART_AUTHOR in record.parts]),
        prs_merged_for_others=len(
            [record for record in merges if PART_MERGED in record.parts and PART_AUTHOR not in record.parts]
        ),
        reviews_submitted=len(of_kind(RecordKind.PR_REVIEW)),
        tickets_created=len(of_kind(RecordKind.TICKET_CREATED)),
        tickets_completed=len({record.reference for record in status_changes if PART_COMPLETED in record.parts}),
        tickets_updated=len(updated_tickets),
        qa_actions=len(
            [
                record
                for record in status_changes
                if _moved_by_person(record) and WorkStatus.IN_QA in (record.from_status, record.to_status)
            ]
        ),
    )


def _moved_by_person(record: ActivityRecord) -> bool:
    """True if this person made the status change themselves (not only credited with completing it)."""
    return any(part.startswith(MOVED_TO_PREFIX) for part in record.parts)


@dataclass(frozen=True)
class RecordPage:
    """One page of records, plus the facts the screen needs to show page buttons."""

    records: tuple[ActivityRecord, ...]
    page: int
    page_size: int
    total_records: int  # all records in the period, not only this page

    @property
    def total_pages(self) -> int:
        """At least 1, so an empty period still shows "page 1 of 1"."""
        return max(1, math.ceil(self.total_records / self.page_size))


def paginate(records: list[ActivityRecord], page: int) -> RecordPage:
    """Cut one page out of the full, already sorted list of records. Pages start at 1."""
    if page < 1:
        raise ValueError(f"Page must be 1 or more, not {page}.")
    start = (page - 1) * PAGE_SIZE
    return RecordPage(
        records=tuple(records[start : start + PAGE_SIZE]),
        page=page,
        page_size=PAGE_SIZE,
        total_records=len(records),
    )  


@dataclass(frozen=True)
class OpenTicket:
    """One open ticket currently assigned to the person."""

    key: str
    title: str
    project_key: str
    status: WorkStatus
    in_status_since: datetime | None  # when it entered its current status (UTC)

    @property
    def status_label(self) -> str:
        return STATUS_LABELS[self.status]


@dataclass(frozen=True)
class CurrentWork:
    """A snapshot of one person's open tickets as of the last successful sync. Not a period count."""

    as_of: datetime  # the last successful sync (UTC)
    open_tickets: tuple[OpenTicket, ...]  # most urgent first

    @property
    def outstanding_tickets(self) -> int:
        return len(self.open_tickets)

    @property
    def work_in_progress(self) -> int:
        return len([ticket for ticket in self.open_tickets if ticket.status in WORK_IN_PROGRESS_STATUSES])


def current_work(activity: TeamActivity, person_ref: str) -> CurrentWork:
    """The open tickets currently assigned to this person, as of the last successful sync."""
    as_of = activity.last_successful_sync_at
    open_tickets: list[OpenTicket] = []
    for item in activity.work_items:
        if item.assignee_ref != person_ref:
            continue
        status = item.status_as_of(as_of)
        if status is None or status == WorkStatus.DONE:
            continue
        open_tickets.append(
            OpenTicket(
                key=item.key,
                title=item.title,
                project_key=item.project_key,
                status=status,
                in_status_since=item.status_since(as_of),
            )
        )
    open_tickets.sort(key=lambda ticket: (OPEN_STATUSES.index(ticket.status), ticket.key))
    return CurrentWork(as_of=as_of, open_tickets=tuple(open_tickets))