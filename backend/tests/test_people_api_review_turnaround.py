"""Tests for the review turnaround section of the person-activity API."""

from fastapi.testclient import TestClient

from app.main import app
from app.repositories.demo import DemoActivityRepository
from app.services.reporting_window import resolve_period
from app.services.review_turnaround import review_turnaround

client = TestClient(app)
URL = "/api/v1/teams/demo-team/people"


def test_the_response_carries_both_figures_and_the_still_waiting_snapshot():
    figures = client.get(f"{URL}/demo-dev-1/activity", params={"period": "12m"}).json()["review_turnaround"]

    assert figures["waiting_for_review"]["count"] > 0
    assert figures["waiting_for_review"]["median_hours"] > 0
    assert figures["giving_reviews"]["count"] > 0
    assert figures["still_waiting"]["count"] >= 1
    assert figures["still_waiting"]["oldest_wait_hours"] > 0


def test_the_figures_use_exactly_the_same_window_as_the_records():
    body = client.get(f"{URL}/demo-dev-1/activity", params={"period": "30d"}).json()

    activity = DemoActivityRepository().get_team_activity("demo-team")
    window = resolve_period(
        "30d",
        timezone_name=activity.timezone,
        connected_on=activity.connected_on,
        last_sync_utc=activity.last_successful_sync_at,
    )
    expected = review_turnaround(
        activity.pull_requests,
        "demo-dev-1",
        start=window.start_utc,
        end=window.end_utc,
        as_of=activity.last_successful_sync_at,
    )

    figures = body["review_turnaround"]
    assert figures["waiting_for_review"] == {
        "median_hours": expected.waiting_for_review.median_hours,
        "count": expected.waiting_for_review.count,
    }
    assert figures["giving_reviews"] == {
        "median_hours": expected.giving_reviews.median_hours,
        "count": expected.giving_reviews.count,
    }


def test_no_data_is_sent_as_null_never_zero():
    figures = client.get(f"{URL}/demo-qa-1/activity", params={"period": "30d"}).json()["review_turnaround"]

    assert figures["waiting_for_review"] == {"median_hours": None, "count": 0}
    assert figures["giving_reviews"] == {"median_hours": None, "count": 0}
    assert figures["still_waiting"] == {"count": 0, "oldest_wait_hours": None}