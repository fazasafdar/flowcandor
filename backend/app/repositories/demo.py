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
- People are clearly fictional (``demo-dev-N`` "Demo Developer N", ``demo-qa-N`` "Demo QA N"), as approved for the
  individual activity preview. The team-level Overview never exposes them.
"""

from __future__ import annotations

import random
import threading
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from typing import Callable
from zoneinfo import ZoneInfo

from app.domain.models import (
    AssigneeChange,
    Commit,
    DataSourceInfo,
    ItemType,
    Person,
    PersonStatus,
    Project,
    PullRequest,
    Push,
    Review,
    ReviewResult,
    ReviewRequest,
    StatusChange,
    TeamActivity,
    TicketUpdate,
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
DEMO_PEOPLE_SEED = DEMO_SEED + 1  # separate sequence for who-did-what, so the original sample data never shifts
DEMO_REVIEW_SEED = DEMO_SEED + 2  # separate sequence for review requests and drafts (added 2026-12-17)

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
_DEVELOPERS: tuple[Person, ...] = tuple(
    Person(ref=f"demo-dev-{n}", display_name=f"Demo Developer {n}", status=PersonStatus.CONFIRMED)
    for n in range(1, 6)
)
_QA_ENGINEERS: tuple[Person, ...] = tuple(
    Person(ref=f"demo-qa-{n}", display_name=f"Demo QA {n}", status=PersonStatus.CONFIRMED)
    for n in range(1, 3)
)
# Ticket owners are always developers. Keep exactly five: the original random sequence picks positions 0-4.
_PERSON_REFS: tuple[str, ...] = tuple(person.ref for person in _DEVELOPERS)
_QA_REFS: tuple[str, ...] = tuple(person.ref for person in _QA_ENGINEERS)
_NEW_BRANCH_SHA = "0" * 10  # how GitHub marks "no previous commit" when a branch is first pushed
_UPDATE_FIELDS = ("priority", "description", "labels", "due date", "story points")
_DRAFT_SHARE = 0.2  # about 1 in 5 sample pull requests start as drafts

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

def _attributed_history(
    events: list[tuple[datetime, WorkStatus]],
    cutoff: datetime,
    creator_ref: str,
    owner_ref: str,
    qa_ref: str,
) -> tuple[StatusChange, ...]:
    """Status history up to the sync cut-off, with who made each change (sample-data rules).

    The first status is set by the creator. Leaving QA (passing or returning work) is done by the ticket's QA
    engineer. Every other change is made by the owning developer.
    """
    history: list[StatusChange] = []
    previous: WorkStatus | None = None
    for moment, status in events:
        at = moment.astimezone(timezone.utc)
        if at >= cutoff:
            break
        if previous is None:
            actor = creator_ref
        elif previous == WorkStatus.IN_QA:
            actor = qa_ref
        else:
            actor = owner_ref
        history.append(StatusChange(at, status, actor))
        previous = status
    return tuple(history)


def _review_outcome(
    people_rng: random.Random,
    author_ref: str,
    first_review_at: datetime | None,
    merged_at: datetime | None,
) -> tuple[tuple[Review, ...], str | None]:
    """Sample review and merger for one pull request (sample-data rules).

    No first review means no review and no merger. Otherwise one developer other than the author reviews at
    ``first_review_at``: an approval if the PR was merged (and the reviewer merged it), or a comment or change
    request if it is still open.
    """
    if first_review_at is None:
        return (), None
    reviewer_ref = people_rng.choice([ref for ref in _PERSON_REFS if ref != author_ref])
    if merged_at is not None:
        return (Review(first_review_at, ReviewResult.APPROVED, reviewer_ref),), reviewer_ref
    result = people_rng.choice((ReviewResult.COMMENTED, ReviewResult.CHANGES_REQUESTED))
    return (Review(first_review_at, result, reviewer_ref),), None


def _review_timeline(
    review_rng: random.Random,
    author_ref: str,
    opened: datetime,
    first_review_at: datetime | None,
    reviewer_ref: str | None,
    cutoff: datetime,
) -> tuple[datetime | None, tuple[ReviewRequest, ...]]:
    """Sample draft time and review request for one pull request (sample-data rules, approved 2026-12-17).

    About 1 in 5 pull requests start as drafts and become ready before their first review. Each pull request
    gets one review request from its author to one other developer: to the developer who reviewed it, at a
    random moment before that review; or, if not reviewed yet, to a randomly chosen developer a few hours after
    it became ready. Nothing happens after the sync cut-off, so no pull request is still a draft at the sync.
    """
    # Roll every die first, always in the same order, so the sequence never depends on the choices below.
    was_draft = review_rng.random() < _DRAFT_SHARE
    ready_share = review_rng.uniform(0.2, 0.6)
    request_share = review_rng.uniform(0.0, 0.5)
    unreviewed_delay_hours = review_rng.uniform(1.0, 6.0)
    other_ref = review_rng.choice([ref for ref in _PERSON_REFS if ref != author_ref])

    end = first_review_at if first_review_at is not None else cutoff
    ready = opened + (end - opened) * ready_share if was_draft else None
    start = ready if ready is not None else opened

    if first_review_at is not None and reviewer_ref is not None:
        requested_at = start + (first_review_at - start) * request_share
        requested_to = reviewer_ref
    else:
        requested_at = start + timedelta(hours=unreviewed_delay_hours)
        requested_to = other_ref
    if requested_at >= cutoff:
        return ready, ()  # the request would come after the sync: not visible yet
    return ready, (ReviewRequest(requested_at, requested_to, author_ref),)


def _pushes_from_commits(
    commits: list[Commit],
    tz: ZoneInfo,
    cutoff: datetime,
    people_rng: random.Random,
) -> tuple[Push, ...]:
    """Sample pushes: one per person, per project, per local day, shortly after that day's last commit.

    ``commits`` must already be sorted by time. A push never happens after the sync cut-off, so every visible
    commit has been pushed.
    """
    groups: dict[tuple[str | None, str, date], list[Commit]] = {}
    for commit in commits:
        day = commit.committed_at.astimezone(tz).date()
        groups.setdefault((commit.author_ref, commit.project_key, day), []).append(commit)

    planned: list[tuple[datetime, str | None, str, str]] = []
    for (author_ref, project_key, _day), group in groups.items():
        last = group[-1]
        pushed_at = last.committed_at + timedelta(minutes=people_rng.uniform(5, 40))
        if pushed_at >= cutoff:
            pushed_at = last.committed_at
        planned.append((pushed_at, author_ref, project_key, last.sha))
    planned.sort(key=lambda entry: entry[0])

    pushes: list[Push] = []
    branch_heads: dict[str, str] = {}
    for number, (pushed_at, author_ref, project_key, head_sha) in enumerate(planned, start=1):
        branch = f"{project_key.lower()}/{author_ref}"
        pushes.append(
            Push(
                event_id=f"demo-push-{number}",
                pushed_at=pushed_at,
                project_key=project_key,
                branch=branch,
                before_sha=branch_heads.get(branch, _NEW_BRANCH_SHA),
                after_sha=head_sha,
                pusher_ref=author_ref,
            )
        )
        branch_heads[branch] = head_sha
    return tuple(pushes)


def _sample_updates(
    people_rng: random.Random,
    created_at: datetime,
    end: datetime,
    owner_ref: str,
    creator_ref: str,
) -> tuple[TicketUpdate, ...]:
    """Zero to two sample field updates between ``created_at`` and ``end``, by the owner or the creator.

    Only the field name is recorded, never its contents.
    """
    count = people_rng.choices((0, 1, 2), weights=(55, 30, 15))[0]
    span = end - created_at
    updates = [
        TicketUpdate(
            at=created_at + span * people_rng.random(),
            field=people_rng.choice(_UPDATE_FIELDS),
            actor_ref=people_rng.choice((owner_ref, creator_ref)),
        )
        for _ in range(count)
    ]
    return tuple(sorted(updates, key=lambda update: update.at))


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
    people_rng = random.Random(DEMO_PEOPLE_SEED)  # who-did-what only; never use the original rng for this
    review_rng = random.Random(DEMO_REVIEW_SEED)  # review requests and drafts only (added 2026-12-17)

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
        qa_ref = people_rng.choice(_QA_REFS)
        creator_pool = _QA_REFS if draft.item_type == ItemType.BUG else _PERSON_REFS
        creator_ref = people_rng.choice(creator_pool)
        history = _attributed_history(draft.events, cutoff, creator_ref, draft.person_ref, qa_ref)
        end = history[-1].at if history[-1].status == WorkStatus.DONE else cutoff
        updates = _sample_updates(people_rng, history[0].at, end, draft.person_ref, creator_ref)
        work_items.append(
            WorkItem(
                key=key,
                title=draft.title,
                project_key=draft.project_key,
                item_type=draft.item_type,
                created_at=history[0].at,
                history=history,
                assignee_ref=draft.person_ref,
                creator_ref=creator_ref,
                assignment_history=(AssigneeChange(history[0].at, draft.person_ref, creator_ref),),
                updates=updates,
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
                visible_first_review = first_review if first_review is not None and first_review < cutoff else None
                visible_merged = merged if merged is not None and merged < cutoff else None
                reviews, merged_by_ref = _review_outcome(
                    people_rng, draft.person_ref, visible_first_review, visible_merged
                )
                reviewer_ref = reviews[0].reviewer_ref if reviews else None
                ready_at, requests = _review_timeline(
                    review_rng, draft.person_ref, opened, visible_first_review, reviewer_ref, cutoff
                )
                pull_requests.append(
                    PullRequest(
                        number=pr_number,
                        title=f"{key}: {draft.title}",
                        project_key=draft.project_key,
                        opened_at=opened,
                        first_review_at=visible_first_review,
                        merged_at=visible_merged,
                        author_ref=draft.person_ref,
                        reviews=reviews,
                        merged_by_ref=merged_by_ref,
                        ready_for_review_at=ready_at,
                        review_requests=requests,
                    )
                )

    commits.sort(key=lambda c: c.committed_at)
    pushes = _pushes_from_commits(commits, tz, cutoff, people_rng)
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
        pushes=pushes,
        people=_DEVELOPERS + _QA_ENGINEERS,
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
