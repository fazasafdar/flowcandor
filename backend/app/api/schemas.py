"""Response schemas for the CEO Overview API.

The Overview is strictly team-level. These schemas contain no person identifiers, scores, rankings or
ratings, and adding any would violate the binding product principles.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel

from app.domain.models import ItemType, WorkStatus


class DataSource(BaseModel):
    kind: Literal["demo", "live"]
    label: str
    disclaimer: str


class AvailableRange(BaseModel):
    earliest: date
    latest: date
    connected_on: date
    history_limit_months: int


class AppliedRange(BaseModel):
    start: date
    end: date
    days: int
    adjusted: bool
    notes: list[str]


class OverviewMeta(BaseModel):
    organization_name: str
    team_id: str
    team_name: str
    timezone: str
    data_source: DataSource
    available_range: AvailableRange
    applied_range: AppliedRange
    last_successful_sync_at: datetime
    generated_at: datetime


class ActivitySummary(BaseModel):
    commits: int
    pull_requests_opened: int
    pull_requests_merged: int
    first_reviews: int
    median_hours_to_first_review: float | None
    items_created: int
    items_completed: int


class ActivityBucket(BaseModel):
    start: date
    end: date
    commits: int
    pull_requests_opened: int
    pull_requests_merged: int
    items_created: int
    items_completed: int
    bugs_raised: int
    bugs_closed: int
    qa_passed: int
    qa_returned: int


class ActivitySeries(BaseModel):
    granularity: Literal["day", "week", "month"]
    buckets: list[ActivityBucket]


class TypeCount(BaseModel):
    item_type: ItemType
    label: str
    count: int


class StatusCount(BaseModel):
    status: WorkStatus
    label: str
    count: int


class WorkSummary(BaseModel):
    completed_total: int
    completed_by_type: list[TypeCount]
    outstanding_total: int
    outstanding_by_status: list[StatusCount]
    as_of: datetime


class WorkItemSummary(BaseModel):
    key: str
    title: str
    item_type: ItemType
    status: WorkStatus
    status_label: str
    days_in_status: int
    project_key: str
    project_name: str


class ProjectFlag(BaseModel):
    code: Literal["target_date_passed", "due_soon", "has_blocked_items"]
    label: str


class ProjectSummary(BaseModel):
    key: str
    name: str
    target_date: date | None
    total_items: int
    done_items: int
    percent_complete: int
    to_do: int
    in_progress: int
    blocked: int
    open_pull_requests: int
    completed_in_range: int
    flags: list[ProjectFlag]
    open_items: list[WorkItemSummary]


RiskCategory = Literal[
    "blocked_item",
    "pr_awaiting_review",
    "qa_queue_aging",
    "target_date_passed",
    "repeated_qa_returns",
]


class RiskItem(BaseModel):
    id: str
    category: RiskCategory
    category_label: str
    severity: Literal["high", "medium"]
    title: str
    detail: str
    project_name: str
    age_days: int | None
    rule: str


class QASummary(BaseModel):
    entered_qa: int
    passed: int
    returned: int
    median_days_in_qa: float | None
    bugs_raised: int
    bugs_closed: int
    in_queue: int
    oldest_in_queue_days: int | None
    queue: list[WorkItemSummary]


class OverviewResponse(BaseModel):
    meta: OverviewMeta
    is_quiet_period: bool
    summary: ActivitySummary
    series: ActivitySeries
    work: WorkSummary
    projects: list[ProjectSummary]
    risks: list[RiskItem]
    qa: QASummary
