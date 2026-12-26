"""Response schemas for the People (individual activity) API.

People appear here only by their FlowCandor ``ref`` and display name. The selector list carries no activity
numbers, because names with counts beside them would work as a ranking.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.api.schemas import AppliedRange, AvailableRange, DataSource
from app.domain.models import WorkStatus
from app.services.person_activity import RecordKind

#: The approved period codes. A test checks they match PERIOD_DAYS in reporting_window.py.
PeriodCode = Literal["7d", "14d", "30d", "3m", "6m", "12m"]


class PersonOption(BaseModel):
    ref: str
    display_name: str


class PeopleMeta(BaseModel):
    team_id: str
    team_name: str
    data_source: DataSource


class PeopleResponse(BaseModel):
    meta: PeopleMeta
    people: list[PersonOption]  # confirmed people only, sorted by name


class PersonActivityMeta(BaseModel):
    team_id: str
    timezone: str
    data_source: DataSource
    period: PeriodCode
    available_range: AvailableRange
    applied_range: AppliedRange  # the exact window, with notes such as "History starts on…"
    last_successful_sync_at: datetime
    generated_at: datetime


class PersonSummary(BaseModel):
    """Counts for the period, all counted from the same records listed below."""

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


class OpenTicketItem(BaseModel):
    key: str
    title: str
    project_key: str
    status: WorkStatus
    status_label: str
    in_status_since: datetime | None


class CurrentWorkSummary(BaseModel):
    """A snapshot as of the last successful sync, not a period count."""

    as_of: datetime
    outstanding_tickets: int
    work_in_progress: int
    open_tickets: list[OpenTicketItem]


class ActivityRecordItem(BaseModel):
    occurred_at: datetime
    source: Literal["github", "jira"]
    kind: RecordKind
    reference: str
    title: str
    project_key: str
    status: str | None
    person_part: str


class RecordsPage(BaseModel):
    page: int
    page_size: int
    total_records: int
    total_pages: int
    items: list[ActivityRecordItem]  # newest first

class MedianFigureItem(BaseModel):
    """A median in hours and how many PRs or requests it is based on.

    median_hours is None when nothing qualified: the screen shows "No data for this period", never 0.
    """

    median_hours: float | None
    count: int

class StillWaitingItem(BaseModel):
    """A snapshot as of the last sync: this person's ready PRs with no review from anyone else yet."""

    count: int
    oldest_wait_hours: float | None  # None when nothing is waiting

class ReviewTurnaroundItem(BaseModel):
    """Both review turnaround figures for the period, plus the still-waiting snapshot. Facts only."""

    waiting_for_review: MedianFigureItem  # "Waiting time for review on their PRs"
    giving_reviews: MedianFigureItem  # "Time to give a review when asked"
    still_waiting: StillWaitingItem

class PersonActivityResponse(BaseModel):
    meta: PersonActivityMeta
    person: PersonOption
    summary: PersonSummary
    current_work: CurrentWorkSummary
    review_turnaround: ReviewTurnaroundItem
    records: RecordsPage    