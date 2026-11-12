"""SAMPLE DATA for the CEO Overview client preview.

Everything produced here is generated and fictional. It does not come from GitHub, Jira, Slack or any real
person, and it must never be presented as real activity. Responses built from it carry
``data_source.kind == "demo"`` and the UI shows a persistent sample-data banner.

How the sample data behaves:
- It is deterministic. The same "last sync" date always produces the same data, so a presentation is
  repeatable.
- It mirrors approved product decisions: history starts at a (sample) connection date, with no 12-month
  backfill; the daily sync happens at 05:00 in the organization's reporting timezone; data is complete only
  up to the last successful sync.
- Person references are opaque placeholders (``sample-developer-N``). The Overview never exposes them.
"""

from __future__ import annotations

import random
import threading
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from typing import Callable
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

DEMO_TEAM_ID = "demo-team"
DEMO_ORGANIZATION_NAME = "Sample Organization"
DEMO_TEAM_NAME = "Sample Product Team"
DEMO_TIMEZONE = "Asia/Karachi"
DEMO_HISTORY_DAYS = 200  # the sample team was "connected" this many days before the latest sync
DEMO_SYNC_TIME = time(5, 0)
DEMO_SEED = 42_2026

DEMO_DATA_SOURCE = DataSourceInfo(
    kind="demo",
    label="Sample data",
    disclaimer=(
        "All figures on this page are generated sample data for a product preview. "
        "They do not represent real GitHub, Jira or employee activity."
    ),
)

_WORK_START_HOUR = 9
_WORK_END_HOUR = 19
_PERSON_REFS = tuple(f"sample-developer-{n}" for n in range(1, 6))

_ACTIONS: dict[ItemType, tuple[str, ...]] = {
    ItemType.STORY: ("Build", "Add", "Implement", "Extend", "Redesign"),
    ItemType.TASK: ("Refactor", "Document", "Upgrade", "Add monitoring for", "Clean up"),
}
_BUG_ISSUES = (
    "validation error",
    "layout breaks on small screens",
    "intermittent timeout",
    "incorrect error message",
    "stale data after refresh",
    "rounding issue",
)


@dataclass(frozen=True)
class _ProjectPlan:
    key: str
    name: str
    target_offset: int | None  # target date, in days relative to the latest sync date
    first_day: int  # first day (relative to the connection date) on which items are created
    last_day: int  # last day on which items are created
    weight: float
    areas: tuple[str, ...]


_PROJECT_PLANS: tuple[_ProjectPlan, ...] = (
    _ProjectPlan("RPT", "Reporting dashboard", -80, 0, 105, 1.0,
                 ("export to CSV", "usage charts", "report scheduler", "filters panel", "PDF summary")),
    _ProjectPlan("REL", "Platform reliability", None, 0, 200, 0.6,
                 ("error alerting", "database backups", "deploy pipeline", "health checks", "log retention")),
    _ProjectPlan("BIL", "Billing migration", -4, 40, 196, 1.0,
                 ("invoice ledger", "tax calculation", "refund flow", "payment reconciliation", "billing emails")),
    _ProjectPlan("CHK", "Checkout flow redesign", 12, 70, 198, 1.2,
                 ("cart summary", "payment step", "address form", "promo code entry", "guest checkout",
                  "shipping options")),
    _ProjectPlan("API", "Partner API v2", 35, 110, 200, 1.0,
                 ("partner authentication", "webhook delivery", "order endpoints", "rate limiting",
                  "API documentation")),
    _ProjectPlan("MOB", "Mobile onboarding", 60, 150, 200, 0.8,
                 ("sign-up screens", "SMS verification", "profile setup", "push permissions", "welcome tour")),
)


@dataclass
class _DraftItem:
    project_key: str
    item_type: ItemType
    title: str
    events: list[tuple[datetime, WorkStatus]]  # local (reporting timezone) times
    person_ref: str
    withhold_review: bool = False
    review_delays_hours: list[float] = field(default_factory=list)


def latest_sync_moment(now_utc: datetime, tz: ZoneInfo) -> datetime:
    """The most recent 05:00 (reporting timezone) at or before ``now_utc``, as a local datetime."""
    now_local = now_utc.astimezone(tz)
    today_sync = datetime.combine(now_local.date(), DEMO_SYNC_TIME, tzinfo=tz)
    if now_local >= today_sync:
        return today_sync
    return datetime.combine(now_local.date() - timedelta(days=1), DEMO_SYNC_TIME, tzinfo=tz)


def _working_time(moment: datetime, rng: random.Random) -> datetime:
    """Move a local datetime into working hours (Mon–Fri, 09:00–19:00)."""
    tz = moment.tzinfo
    day = moment.date()
    if moment.hour >= _WORK_END_HOUR:
        day += timedelta(days=1)
        moment = datetime.combine(day, time(_WORK_START_HOUR), tzinfo=tz) + timedelta(minutes=rng.randint(0, 150))
    elif moment.hour < _WORK_START_HOUR:
        moment = datetime.combine(day, time(_WORK_START_HOUR), tzinfo=tz) + timedelta(minutes=rng.randint(0, 150))
    while moment.weekday() >= 5:
        day = moment.date() + timedelta(days=1)
        moment = datetime.combine(day, time(_WORK_START_HOUR), tzinfo=tz) + timedelta(minutes=rng.randint(0, 150))
    return moment


def _title(rng: random.Random, plan: _ProjectPlan, item_type: ItemType) -> str:
    area = rng.choice(plan.areas)
    if item_type == ItemType.BUG:
        return f"{area[0].upper()}{area[1:]}: {rng.choice(_BUG_ISSUES)}"
    return f"{rng.choice(_ACTIONS[item_type])} {area}"


def _simulate_lifecycle(rng: random.Random, created: datetime, item_type: ItemType) -> list[tuple[datetime, WorkStatus]]:
    events: list[tuple[datetime, WorkStatus]] = [(created, WorkStatus.TO_DO)]
    moment = created

    def move(status: WorkStatus, min_days: float, max_days: float) -> None:
        nonlocal moment
        moment = _working_time(moment + timedelta(days=rng.uniform(min_days, max_days)), rng)
        events.append((moment, status))

    move(WorkStatus.IN_PROGRESS, 0.1, 3.5)
    if rng.random() < 0.09:
        move(WorkStatus.BLOCKED, 0.5, 2.0)
        move(WorkStatus.IN_PROGRESS, 1.5, 6.0)

    dev_days = {ItemType.STORY: (1.5, 5.0), ItemType.BUG: (0.5, 2.5), ItemType.TASK: (0.5, 3.0)}[item_type]
    needs_qa = item_type != ItemType.TASK or rng.random() < 0.35
    qa_returns = 0
    while True:
        move(WorkStatus.IN_REVIEW, *dev_days)
        if not needs_qa:
            move(WorkStatus.DONE, 0.2, 1.8)
            break
        move(WorkStatus.IN_QA, 0.2, 1.8)
        return_chance = 0.2 if qa_returns == 0 else 0.12
        if qa_returns < 2 and rng.random() < return_chance:
            move(WorkStatus.IN_PROGRESS, 0.3, 2.0)
            qa_returns += 1
            dev_days = (0.3, 1.5)
            continue
        move(WorkStatus.DONE, 0.3, 2.2)
        break
    return events


def _scenario_items(sync_local: datetime) -> list[_DraftItem]:
    """Hand-written sample situations so the preview always shows each kind of team-level risk."""

    def at(business_days_before_sync: int) -> datetime:
        """11:00 on the Nth working day before the sync date (distinct N give distinct times)."""
        day = sync_local.date()
        counted = 0
        while counted < business_days_before_sync:
            day -= timedelta(days=1)
            if day.weekday() < 5:
                counted += 1
        return datetime.combine(day, time(11, 0), tzinfo=sync_local.tzinfo)

    S = WorkStatus
    return [
        _DraftItem("CHK", ItemType.STORY, "Payment step: address validation",
                   [(at(9), S.TO_DO), (at(7), S.IN_PROGRESS), (at(3), S.IN_REVIEW)],
                   _PERSON_REFS[0], withhold_review=True),
        _DraftItem("BIL", ItemType.TASK, "Migrate legacy invoices to the new ledger",
                   [(at(15), S.TO_DO), (at(11), S.IN_PROGRESS), (at(5), S.BLOCKED)],
                   _PERSON_REFS[1]),
        _DraftItem("API", ItemType.STORY, "Rate-limit headers for partner endpoints",
                   [(at(7), S.TO_DO), (at(5), S.IN_PROGRESS), (at(1), S.BLOCKED)],
                   _PERSON_REFS[2]),
        _DraftItem("MOB", ItemType.STORY, "SMS verification step",
                   [(at(10), S.TO_DO), (at(8), S.IN_PROGRESS), (at(6), S.IN_REVIEW), (at(3), S.IN_QA)],
                   _PERSON_REFS[3], review_delays_hours=[5.0]),
        _DraftItem("CHK", ItemType.BUG, "Promo code entry: rounding issue on mixed-currency carts",
                   [(at(12), S.TO_DO), (at(11), S.IN_PROGRESS), (at(10), S.IN_REVIEW), (at(9), S.IN_QA),
                    (at(8), S.IN_PROGRESS), (at(7), S.IN_REVIEW), (at(6), S.IN_QA), (at(4), S.IN_PROGRESS)],
                   _PERSON_REFS[4], review_delays_hours=[3.0, 2.0]),
    ]


def generate_demo_activity(now_utc: datetime) -> TeamActivity:
    """Build the sample team's activity as it would look after the most recent 05:00 sync."""
    tz = ZoneInfo(DEMO_TIMEZONE)
    sync_local = latest_sync_moment(now_utc, tz)
    sync_date = sync_local.date()
    cutoff = sync_local.astimezone(timezone.utc)
    connected_on = sync_date - timedelta(days=DEMO_HISTORY_DAYS)
    rng = random.Random(DEMO_SEED)

    projects = tuple(
        Project(
            key=plan.key,
            name=plan.name,
            target_date=None if plan.target_offset is None else sync_date + timedelta(days=plan.target_offset),
        )
        for plan in _PROJECT_PLANS
    )

    drafts: list[_DraftItem] = []
    for day_index in range(DEMO_HISTORY_DAYS + 1):
        day = connected_on + timedelta(days=day_index)
        if day.weekday() >= 5:
            continue
        candidates = [p for p in _PROJECT_PLANS if p.first_day <= day_index <= p.last_day]
        for _ in range(rng.choice((2, 3, 3, 4))):
            plan = rng.choices(candidates, weights=[p.weight for p in candidates])[0]
            item_type = rng.choices((ItemType.STORY, ItemType.BUG, ItemType.TASK), weights=(45, 25, 30))[0]
            created = datetime.combine(day, time(_WORK_START_HOUR), tzinfo=tz) + timedelta(hours=rng.uniform(0, 8.5))
            drafts.append(
                _DraftItem(
                    project_key=plan.key,
                    item_type=item_type,
                    title=_title(rng, plan, item_type),
                    events=_simulate_lifecycle(rng, created, item_type),
                    person_ref=rng.choice(_PERSON_REFS),
                )
            )
    drafts.extend(_scenario_items(sync_local))
    drafts.sort(key=lambda d: d.events[0][0])

    def utc(moment: datetime) -> datetime:
        return moment.astimezone(timezone.utc)

    work_items: list[WorkItem] = []
    pull_requests: list[PullRequest] = []
    commits: list[Commit] = []
    pr_number = 100

    for index, draft in enumerate(drafts, start=1):
        if utc(draft.events[0][0]) >= cutoff:
            continue  # created after the latest sync: not visible yet
        key = f"DEMO-{index}"
        history = tuple(StatusChange(utc(t), s) for t, s in draft.events if utc(t) < cutoff)
        work_items.append(
            WorkItem(
                key=key,
                title=draft.title,
                project_key=draft.project_key,
                item_type=draft.item_type,
                created_at=history[0].at,
                history=history,
                assignee_ref=draft.person_ref,
            )
        )

        review_round = 0
        for position, (start, status) in enumerate(draft.events):
            end = draft.events[position + 1][0] if position + 1 < len(draft.events) else sync_local
            if status == WorkStatus.IN_PROGRESS:
                span = max(end - start, timedelta(hours=2))
                count = min(12, max(1, round(span.total_seconds() / 86400 * rng.uniform(1.0, 2.6))))
                for _ in range(count):
                    committed = utc(_working_time(start + span * rng.random(), rng))
                    if committed < cutoff:
                        commits.append(Commit(f"{rng.getrandbits(40):010x}", draft.project_key, committed, draft.person_ref))
            elif status == WorkStatus.IN_REVIEW:
                pr_number += 1
                if draft.review_delays_hours:
                    delay = draft.review_delays_hours[min(review_round, len(draft.review_delays_hours) - 1)]
                else:
                    delay = rng.uniform(1.5, 30.0)
                review_round += 1
                opened = utc(start)
                merged = utc(end) if position + 1 < len(draft.events) else None
                first_review = None if draft.withhold_review else opened + timedelta(hours=delay)
                if first_review is not None and merged is not None and first_review >= merged:
                    first_review = opened + (merged - opened) * 0.6
                if opened >= cutoff:
                    continue
                pull_requests.append(
                    PullRequest(
                        number=pr_number,
                        title=f"{key}: {draft.title}",
                        project_key=draft.project_key,
                        opened_at=opened,
                        first_review_at=first_review if first_review is not None and first_review < cutoff else None,
                        merged_at=merged if merged is not None and merged < cutoff else None,
                        author_ref=draft.person_ref,
                    )
                )

    commits.sort(key=lambda c: c.committed_at)
    return TeamActivity(
        organization_name=DEMO_ORGANIZATION_NAME,
        team_id=DEMO_TEAM_ID,
        team_name=DEMO_TEAM_NAME,
        timezone=DEMO_TIMEZONE,
        connected_on=connected_on,
        last_successful_sync_at=cutoff,
        data_source=DEMO_DATA_SOURCE,
        projects=projects,
        work_items=tuple(work_items),
        pull_requests=tuple(pull_requests),
        commits=tuple(commits),
    )


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class DemoActivityRepository:
    """Serves the single sample team. Unknown team IDs return ``None`` (no cross-team data)."""

    def __init__(self, clock: Callable[[], datetime] = _utc_now) -> None:
        self._clock = clock
        self._lock = threading.Lock()
        self._cached: tuple[datetime, TeamActivity] | None = None

    def get_team_activity(self, team_id: str) -> TeamActivity | None:
        if team_id != DEMO_TEAM_ID:
            return None
        sync_moment = latest_sync_moment(self._clock(), ZoneInfo(DEMO_TIMEZONE))
        with self._lock:
            if self._cached is None or self._cached[0] != sync_moment:
                self._cached = (sync_moment, generate_demo_activity(self._clock()))
            return self._cached[1]
