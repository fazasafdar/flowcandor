from datetime import date, datetime, timezone

from app.domain.models import WorkStatus
from app.services.overview import bucket_ranges, build_overview
from app.services.reporting_window import resolve_window
from tests.helpers import SECRET_PERSON, known_activity

GENERATED = datetime(2026, 11, 10, 4, 0, tzinfo=timezone.utc)


def overview(start, end):
    activity = known_activity()
    window = resolve_window(
        start, end,
        timezone_name=activity.timezone,
        connected_on=activity.connected_on,
        last_sync_utc=activity.last_successful_sync_at,
    )
    return build_overview(activity, window, GENERATED)


def test_activity_summary_counts_match_the_fixture():
    o = overview(date(2026, 11, 1), date(2026, 11, 10))
    s = o.summary
    assert (s.commits, s.pull_requests_opened, s.pull_requests_merged, s.first_reviews) == (3, 3, 1, 2)
    assert s.median_hours_to_first_review == 8.0  # median of 6h and 10h
    assert (s.items_created, s.items_completed) == (4, 1)
    assert o.is_quiet_period is False


def test_daily_buckets_use_the_reporting_timezone_not_utc():
    o = overview(date(2026, 11, 1), date(2026, 11, 10))
    by_day = {b.start: b for b in o.series.buckets}
    assert o.series.granularity == "day"
    # Both late-evening commits fall on 4 Nov in UTC, but on 4 Nov and 5 Nov in Asia/Karachi.
    assert by_day[date(2026, 11, 4)].commits == 1
    assert by_day[date(2026, 11, 5)].commits == 1
    # The bug created at 23:30 local on 4 Nov counts on 4 Nov.
    assert by_day[date(2026, 11, 4)].bugs_raised == 1


def test_outstanding_work_is_reported_as_of_the_end_of_the_window():
    o = overview(date(2026, 11, 1), date(2026, 11, 10))
    counts = {c.status: c.count for c in o.work.outstanding_by_status}
    assert o.work.outstanding_total == 3
    assert counts[WorkStatus.BLOCKED] == 1 and counts[WorkStatus.IN_QA] == 1 and counts[WorkStatus.TO_DO] == 1
    assert {t.item_type.value: t.count for t in o.work.completed_by_type} == {"story": 1, "bug": 0, "task": 0}


def test_historical_window_shows_state_at_that_time():
    o = overview(date(2026, 11, 4), date(2026, 11, 5))
    counts = {c.status: c.count for c in o.work.outstanding_by_status}
    assert o.summary.commits == 2
    assert o.work.outstanding_total == 3  # T-4 did not exist yet
    assert counts[WorkStatus.IN_QA] == 2 and counts[WorkStatus.IN_PROGRESS] == 1
    assert o.summary.items_completed == 0


def test_quiet_period_is_reported_honestly():
    o = overview(date(2026, 11, 1), date(2026, 11, 1))
    assert o.is_quiet_period is True
    assert o.summary.commits == 0 and o.work.outstanding_total == 0 and o.risks == []


def test_qa_activity():
    qa = overview(date(2026, 11, 1), date(2026, 11, 10)).qa
    assert (qa.entered_qa, qa.passed, qa.returned) == (4, 1, 2)
    assert qa.median_days_in_qa == 1.0
    assert (qa.bugs_raised, qa.bugs_closed) == (1, 0)
    assert qa.in_queue == 1 and qa.oldest_in_queue_days == 1
    assert [i.key for i in qa.queue] == ["T-3"]


def test_only_projects_with_open_work_are_listed_with_factual_progress():
    projects = overview(date(2026, 11, 1), date(2026, 11, 10)).projects
    assert [p.key for p in projects] == ["P1", "P2"]  # P3 has no work; sorted by target date
    p1, p2 = projects
    assert (p1.total_items, p1.done_items, p1.percent_complete, p1.blocked) == (2, 1, 50, 1)
    assert {f.code for f in p1.flags} == {"target_date_passed", "has_blocked_items"}
    assert (p2.to_do, p2.in_progress, p2.open_pull_requests) == (1, 1, 2)
    assert [f.code for f in p2.flags] == ["due_soon"]


def test_risks_follow_the_documented_rules_and_order():
    risks = overview(date(2026, 11, 1), date(2026, 11, 10)).risks
    assert [(r.category, r.severity) for r in risks] == [
        ("target_date_passed", "high"),
        ("pr_awaiting_review", "medium"),  # 4 days
        ("blocked_item", "medium"),  # 3 days
        ("repeated_qa_returns", "medium"),
    ]
    assert risks[1].title == "PR #2 waiting 4 days for a first review"
    assert all(r.rule for r in risks)


def test_overview_never_exposes_person_identifiers():
    payload = overview(date(2026, 11, 1), date(2026, 11, 10)).model_dump_json()
    assert SECRET_PERSON not in payload
    assert "assignee" not in payload and "author" not in payload


def test_bucket_granularity():
    assert bucket_ranges(date(2026, 1, 1), date(2026, 1, 31))[0] == "day"
    granularity, weeks = bucket_ranges(date(2026, 1, 1), date(2026, 3, 31))
    assert granularity == "week"
    assert weeks[0] == (date(2026, 1, 1), date(2026, 1, 4))  # clipped to the range, weeks end on Sunday
    assert weeks[1][0].weekday() == 0
    granularity, months = bucket_ranges(date(2025, 11, 11), date(2026, 11, 10))
    assert granularity == "month" and len(months) == 13
    assert months[0] == (date(2025, 11, 11), date(2025, 11, 30))
