"""CEO Overview: team-level facts for a reporting window.

Every figure is a deterministic count or duration computed from source records. Nothing here scores,
ranks or rates people, and no person identifier reaches the response. Risk items come from fixed,
documented rules (see ``RISK_RULES``) and describe work, never individuals.

When real data arrives in Supabase PostgreSQL, these aggregations should move into SQL queries behind
the repository ("the database owns the facts"). The response contract stays the same.
"""

from __future__ import annotations

from collections import Counter
from datetime import date, datetime, timedelta
from statistics import median
from zoneinfo import ZoneInfo

from app.api.schemas import (
    ActivityBucket,
    ActivitySeries,
    ActivitySummary,
    AppliedRange,
    AvailableRange,
    DataSource,
    OverviewMeta,
    OverviewResponse,
    ProjectFlag,
    ProjectSummary,
    QASummary,
    RiskItem,
    StatusCount,
    TypeCount,
    WorkItemSummary,
    WorkSummary,
)
from app.domain.models import (
    ITEM_TYPE_LABELS,
    OPEN_STATUSES,
    STATUS_LABELS,
    WORK_IN_PROGRESS_STATUSES,
    ItemType,
    Project,
    TeamActivity,
    WorkItem,
    WorkStatus,
)
from app.services.reporting_window import HISTORY_LIMIT_MONTHS, ReportingWindow

PR_REVIEW_WAIT_DAYS = 3
QA_QUEUE_AGE_DAYS = 3
HIGH_SEVERITY_DAYS = 5
DUE_SOON_DAYS = 14
REPEATED_QA_RETURNS = 2

RISK_RULES = {
    "blocked_item": "Work item is in a blocked status. High when blocked for 5 days or more.",
    "pr_awaiting_review": "Pull request open for 3+ days without a first review. High at 5+ days.",
    "qa_queue_aging": "Work item waiting in QA for 3+ days. High at 5+ days.",
    "target_date_passed": "Project target date has passed while work items are still open.",
    "repeated_qa_returns": "Open work item returned from QA 2 or more times.",
}
RISK_LABELS = {
    "blocked_item": "Blocked work",
    "pr_awaiting_review": "Review delay",
    "qa_queue_aging": "QA delay",
    "target_date_passed": "Missed target date",
    "repeated_qa_returns": "Repeated QA returns",
}
_STATUS_ORDER = {status: position for position, status in enumerate(OPEN_STATUSES)}

_SUMMARY_FIELDS = (
    "commits",
    "pull_requests_opened",
    "pull_requests_merged",
    "items_created",
    "items_completed",
    "bugs_raised",
    "bugs_closed",
    "qa_passed",
    "qa_returned",
)


def _days(delta: timedelta) -> int:
    return max(0, int(delta.total_seconds() // 86400))


def _plural(count: int, word: str) -> str:
    return f"{count} {word}" if count == 1 else f"{count} {word}s"


def _age(days: int) -> str:
    return "less than a day" if days < 1 else _plural(days, "day")


def bucket_ranges(start: date, end: date) -> tuple[str, list[tuple[date, date]]]:
    """Split ``start..end`` into day, week (Mon–Sun) or month buckets, clipped to the range."""
    days = (end - start).days + 1
    if days <= 31:
        return "day", [(start + timedelta(days=n), start + timedelta(days=n)) for n in range(days)]

    ranges: list[tuple[date, date]] = []
    cursor = start
    granularity = "week" if days <= 183 else "month"
    while cursor <= end:
        if granularity == "week":
            bucket_end = cursor + timedelta(days=6 - cursor.weekday())
        else:
            next_month = (cursor.replace(day=28) + timedelta(days=4)).replace(day=1)
            bucket_end = next_month - timedelta(days=1)
        bucket_end = min(bucket_end, end)
        ranges.append((cursor, bucket_end))
        cursor = bucket_end + timedelta(days=1)
    return granularity, ranges


class _Buckets:
    def __init__(self, start: date, end: date, zone: ZoneInfo) -> None:
        self.zone = zone
        self.granularity, self.ranges = bucket_ranges(start, end)
        self.index: dict[date, int] = {}
        for position, (bucket_start, bucket_end) in enumerate(self.ranges):
            day = bucket_start
            while day <= bucket_end:
                self.index[day] = position
                day += timedelta(days=1)
        self.counts = [Counter() for _ in self.ranges]
        self.totals: Counter = Counter()

    def add(self, field: str, moment: datetime) -> None:
        position = self.index.get(moment.astimezone(self.zone).date())
        if position is None:  # cannot happen for in-window moments; guards against misuse
            return
        self.counts[position][field] += 1
        self.totals[field] += 1

    def series(self) -> ActivitySeries:
        return ActivitySeries(
            granularity=self.granularity,
            buckets=[
                ActivityBucket(start=s, end=e, **{name: counts[name] for name in _SUMMARY_FIELDS})
                for (s, e), counts in zip(self.ranges, self.counts)
            ],
        )


def _item_summary(item: WorkItem, status: WorkStatus, moment: datetime, projects: dict[str, Project]) -> WorkItemSummary:
    since = item.status_since(moment) or item.created_at
    project = projects.get(item.project_key)
    return WorkItemSummary(
        key=item.key,
        title=item.title,
        item_type=item.item_type,
        status=status,
        status_label=STATUS_LABELS[status],
        days_in_status=_days(moment - since),
        project_key=item.project_key,
        project_name=project.name if project else item.project_key,
    )


def _sort_items(items: list[WorkItemSummary]) -> list[WorkItemSummary]:
    return sorted(items, key=lambda i: (_STATUS_ORDER[i.status], -i.days_in_status, i.key))


def build_overview(activity: TeamActivity, window: ReportingWindow, generated_at: datetime) -> OverviewResponse:
    zone = ZoneInfo(activity.timezone)
    start_utc, end_utc = window.start_utc, window.end_utc
    projects = {project.key: project for project in activity.projects}
    buckets = _Buckets(window.start, window.end, zone)

    def in_window(moment: datetime | None) -> bool:
        return moment is not None and start_utc <= moment < end_utc

    # --- GitHub activity -------------------------------------------------------------------------------
    for commit in activity.commits:
        if in_window(commit.committed_at):
            buckets.add("commits", commit.committed_at)

    review_hours: list[float] = []
    first_reviews = 0
    for pr in activity.pull_requests:
        if in_window(pr.opened_at):
            buckets.add("pull_requests_opened", pr.opened_at)
        if in_window(pr.merged_at):
            buckets.add("pull_requests_merged", pr.merged_at)
        if in_window(pr.first_review_at):
            first_reviews += 1
            review_hours.append((pr.first_review_at - pr.opened_at).total_seconds() / 3600)

    # --- Jira activity ---------------------------------------------------------------------------------
    completed_by_type: Counter = Counter()
    qa_entered = 0
    qa_days: list[float] = []
    outstanding: Counter = Counter()
    open_items: dict[str, list[WorkItemSummary]] = {key: [] for key in projects}
    project_counts: dict[str, Counter] = {key: Counter() for key in projects}
    qa_queue: list[WorkItemSummary] = []
    risks: list[RiskItem] = []

    for item in activity.work_items:
        if item.created_at >= end_utc:
            continue
        if in_window(item.created_at):
            buckets.add("items_created", item.created_at)
            if item.item_type == ItemType.BUG:
                buckets.add("bugs_raised", item.created_at)

        qa_started: datetime | None = None
        for previous, change in item.transitions():
            if change.at >= end_utc:
                break
            if change.status == WorkStatus.IN_QA:
                qa_started = change.at
            if not in_window(change.at):
                continue
            if change.status == WorkStatus.DONE:
                buckets.add("items_completed", change.at)
                completed_by_type[item.item_type] += 1
                project_counts.setdefault(item.project_key, Counter())["completed_in_range"] += 1
                if item.item_type == ItemType.BUG:
                    buckets.add("bugs_closed", change.at)
            if change.status == WorkStatus.IN_QA:
                qa_entered += 1
            if previous == WorkStatus.IN_QA and change.status == WorkStatus.DONE:
                buckets.add("qa_passed", change.at)
                if qa_started is not None:
                    qa_days.append((change.at - qa_started).total_seconds() / 86400)
            elif previous == WorkStatus.IN_QA and change.status != WorkStatus.IN_QA:
                buckets.add("qa_returned", change.at)

        status = item.status_as_of(end_utc)
        counts = project_counts.setdefault(item.project_key, Counter())
        counts["total"] += 1
        if status is None or status == WorkStatus.DONE:
            counts["done"] += status == WorkStatus.DONE
            continue

        # Open at the end of the window.
        outstanding[status] += 1
        summary = _item_summary(item, status, end_utc, projects)
        open_items.setdefault(item.project_key, []).append(summary)
        if status == WorkStatus.TO_DO:
            counts["to_do"] += 1
        elif status == WorkStatus.BLOCKED:
            counts["blocked"] += 1
        elif status in WORK_IN_PROGRESS_STATUSES:
            counts["in_progress"] += 1
        if status == WorkStatus.IN_QA:
            qa_queue.append(summary)

        age = summary.days_in_status
        project_name = summary.project_name
        if status == WorkStatus.BLOCKED:
            risks.append(RiskItem(
                id=f"blocked_item:{item.key}", category="blocked_item", category_label=RISK_LABELS["blocked_item"],
                severity="high" if age >= HIGH_SEVERITY_DAYS else "medium",
                title=f"{item.key} blocked for {_age(age)}", detail=item.title,
                project_name=project_name, age_days=age, rule=RISK_RULES["blocked_item"],
            ))
        if status == WorkStatus.IN_QA and age >= QA_QUEUE_AGE_DAYS:
            risks.append(RiskItem(
                id=f"qa_queue_aging:{item.key}", category="qa_queue_aging", category_label=RISK_LABELS["qa_queue_aging"],
                severity="high" if age >= HIGH_SEVERITY_DAYS else "medium",
                title=f"{item.key} waiting in QA for {_age(age)}", detail=item.title,
                project_name=project_name, age_days=age, rule=RISK_RULES["qa_queue_aging"],
            ))
        returns = item.qa_returns_before(end_utc)
        if returns >= REPEATED_QA_RETURNS:
            risks.append(RiskItem(
                id=f"repeated_qa_returns:{item.key}", category="repeated_qa_returns",
                category_label=RISK_LABELS["repeated_qa_returns"], severity="medium",
                title=f"{item.key} returned from QA {returns} times", detail=item.title,
                project_name=project_name, age_days=None, rule=RISK_RULES["repeated_qa_returns"],
            ))

    for pr in activity.pull_requests:
        if not pr.is_open_at(end_utc):
            continue
        project_counts.setdefault(pr.project_key, Counter())["open_prs"] += 1
        if not pr.awaiting_first_review_at(end_utc):
            continue
        project = projects.get(pr.project_key)
        age = _days(end_utc - pr.opened_at)
        if age >= PR_REVIEW_WAIT_DAYS:
            risks.append(RiskItem(
                id=f"pr_awaiting_review:{pr.number}", category="pr_awaiting_review",
                category_label=RISK_LABELS["pr_awaiting_review"],
                severity="high" if age >= HIGH_SEVERITY_DAYS else "medium",
                title=f"PR #{pr.number} waiting {_age(age)} for a first review", detail=pr.title,
                project_name=project.name if project else pr.project_key, age_days=age,
                rule=RISK_RULES["pr_awaiting_review"],
            ))

    # --- Projects --------------------------------------------------------------------------------------
    project_summaries: list[ProjectSummary] = []
    for key, project in projects.items():
        counts = project_counts.get(key, Counter())
        items = _sort_items(open_items.get(key, []))
        if not items:
            continue  # only projects with open work are "active"
        flags: list[ProjectFlag] = []
        if project.target_date is not None:
            remaining = (project.target_date - window.end).days
            if remaining < 0:
                flags.append(ProjectFlag(code="target_date_passed", label=f"Target date passed {_plural(-remaining, 'day')} ago"))
                risks.append(RiskItem(
                    id=f"target_date_passed:{key}", category="target_date_passed",
                    category_label=RISK_LABELS["target_date_passed"], severity="high",
                    title=f"{project.name} is past its target date",
                    detail=f"Target {project.target_date.isoformat()}; {_plural(len(items), 'open item')} remaining.",
                    project_name=project.name, age_days=-remaining, rule=RISK_RULES["target_date_passed"],
                ))
            elif remaining <= DUE_SOON_DAYS:
                flags.append(ProjectFlag(code="due_soon", label=f"Due in {_plural(remaining, 'day')}"))
        if counts["blocked"]:
            flags.append(ProjectFlag(code="has_blocked_items", label=f"{_plural(counts['blocked'], 'blocked item')}"))
        total = counts["total"]
        project_summaries.append(ProjectSummary(
            key=key,
            name=project.name,
            target_date=project.target_date,
            total_items=total,
            done_items=counts["done"],
            percent_complete=round(100 * counts["done"] / total) if total else 0,
            to_do=counts["to_do"],
            in_progress=counts["in_progress"],
            blocked=counts["blocked"],
            open_pull_requests=counts["open_prs"],
            completed_in_range=counts["completed_in_range"],
            flags=flags,
            open_items=items,
        ))
    project_summaries.sort(key=lambda p: (p.target_date is None, p.target_date or date.max, p.name))

    risks.sort(key=lambda r: (r.severity != "high", -(r.age_days or 0), r.id))

    # --- Assemble --------------------------------------------------------------------------------------
    totals = buckets.totals
    summary = ActivitySummary(
        commits=totals["commits"],
        pull_requests_opened=totals["pull_requests_opened"],
        pull_requests_merged=totals["pull_requests_merged"],
        first_reviews=first_reviews,
        median_hours_to_first_review=round(median(review_hours), 1) if review_hours else None,
        items_created=totals["items_created"],
        items_completed=totals["items_completed"],
    )
    is_quiet = not any((summary.commits, summary.pull_requests_opened, summary.pull_requests_merged,
                        summary.first_reviews, summary.items_created, summary.items_completed, qa_entered))
    qa_queue_sorted = sorted(qa_queue, key=lambda i: (-i.days_in_status, i.key))

    return OverviewResponse(
        meta=OverviewMeta(
            organization_name=activity.organization_name,
            team_id=activity.team_id,
            team_name=activity.team_name,
            timezone=activity.timezone,
            data_source=DataSource(
                kind=activity.data_source.kind,
                label=activity.data_source.label,
                disclaimer=activity.data_source.disclaimer,
            ),
            available_range=AvailableRange(
                earliest=window.earliest_available,
                latest=window.latest_available,
                connected_on=activity.connected_on,
                history_limit_months=HISTORY_LIMIT_MONTHS,
            ),
            applied_range=AppliedRange(
                start=window.start, end=window.end, days=window.days,
                adjusted=window.adjusted, notes=list(window.notes),
            ),
            last_successful_sync_at=activity.last_successful_sync_at,
            generated_at=generated_at,
        ),
        is_quiet_period=is_quiet,
        summary=summary,
        series=buckets.series(),
        work=WorkSummary(
            completed_total=totals["items_completed"],
            completed_by_type=[
                TypeCount(item_type=t, label=ITEM_TYPE_LABELS[t], count=completed_by_type[t]) for t in ItemType
            ],
            outstanding_total=sum(outstanding.values()),
            outstanding_by_status=[
                StatusCount(status=s, label=STATUS_LABELS[s], count=outstanding[s]) for s in OPEN_STATUSES
            ],
            as_of=end_utc,
        ),
        projects=project_summaries,
        risks=risks,
        qa=QASummary(
            entered_qa=qa_entered,
            passed=totals["qa_passed"],
            returned=totals["qa_returned"],
            median_days_in_qa=round(median(qa_days), 1) if qa_days else None,
            bugs_raised=totals["bugs_raised"],
            bugs_closed=totals["bugs_closed"],
            in_queue=len(qa_queue),
            oldest_in_queue_days=qa_queue_sorted[0].days_in_status if qa_queue_sorted else None,
            queue=qa_queue_sorted,
        ),
    )
