from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from app.domain.models import WorkStatus
from app.repositories.demo import (
    DEMO_HISTORY_DAYS,
    DEMO_TEAM_ID,
    DemoActivityRepository,
    generate_demo_activity,
)
from app.services.overview import build_overview
from app.services.reporting_window import resolve_window

KARACHI = ZoneInfo("Asia/Karachi")
NOW = datetime(2026, 11, 10, 9, 30, tzinfo=KARACHI).astimezone(timezone.utc)


def test_sample_data_is_labelled_as_sample_data():
    activity = generate_demo_activity(NOW)
    assert activity.data_source.kind == "demo"
    assert "sample data" in activity.data_source.disclaimer.lower()
    assert all(item.key.startswith("DEMO-") for item in activity.work_items)


def test_generation_is_deterministic_for_the_same_sync():
    later_same_day = datetime(2026, 11, 10, 22, 0, tzinfo=KARACHI).astimezone(timezone.utc)
    assert generate_demo_activity(NOW) == generate_demo_activity(later_same_day)


def test_last_sync_is_the_most_recent_5am_in_the_reporting_timezone():
    assert generate_demo_activity(NOW).last_successful_sync_at == datetime(2026, 11, 10, 5, tzinfo=KARACHI)
    before_sync = datetime(2026, 11, 10, 4, 59, tzinfo=KARACHI).astimezone(timezone.utc)
    assert generate_demo_activity(before_sync).last_successful_sync_at == datetime(2026, 11, 9, 5, tzinfo=KARACHI)


def test_history_grows_from_the_connection_date_and_stops_at_the_last_sync():
    activity = generate_demo_activity(NOW)
    cutoff = activity.last_successful_sync_at
    first_moment = datetime.combine(activity.connected_on, datetime.min.time(), tzinfo=KARACHI)
    assert activity.connected_on == cutoff.astimezone(KARACHI).date() - timedelta(days=DEMO_HISTORY_DAYS)
    moments = [c.at for i in activity.work_items for c in i.history]
    moments += [c.committed_at for c in activity.commits]
    moments += [m for pr in activity.pull_requests for m in (pr.opened_at, pr.first_review_at, pr.merged_at) if m]
    assert all(first_moment <= m < cutoff for m in moments)
    assert all(m.tzinfo is not None and m.utcoffset() == timedelta(0) for m in moments)


def test_item_histories_are_chronological_and_start_as_to_do():
    for item in generate_demo_activity(NOW).work_items:
        assert item.history[0].status == WorkStatus.TO_DO
        assert all(a.at < b.at for a, b in zip(item.history, item.history[1:]))


def test_preview_shows_every_kind_of_team_level_risk():
    activity = generate_demo_activity(NOW)
    window = resolve_window(None, None, timezone_name=activity.timezone,
                            connected_on=activity.connected_on, last_sync_utc=activity.last_successful_sync_at)
    categories = {risk.category for risk in build_overview(activity, window, NOW).risks}
    assert categories == {"blocked_item", "pr_awaiting_review", "qa_queue_aging",
                          "target_date_passed", "repeated_qa_returns"}


def test_repository_only_serves_the_sample_team():
    repository = DemoActivityRepository(clock=lambda: NOW)
    assert repository.get_team_activity(DEMO_TEAM_ID) is repository.get_team_activity(DEMO_TEAM_ID)  # cached
    assert repository.get_team_activity("another-team") is None
