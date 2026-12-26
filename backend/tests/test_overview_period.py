"""Tests for period codes on the Overview API (approved 2026-12-26: one date calculation for every page)."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
OVERVIEW = "/api/v1/teams/demo-team/overview"
ACTIVITY = "/api/v1/teams/demo-team/people/demo-dev-1/activity"
PERIODS = ("7d", "14d", "30d", "3m", "6m", "12m")


def applied_range(url: str, period: str) -> dict:
    response = client.get(url, params={"period": period})
    assert response.status_code == 200
    return response.json()["meta"]["applied_range"]


def test_every_period_covers_the_same_dates_on_the_overview_and_the_people_page():
    for period in PERIODS:
        assert applied_range(OVERVIEW, period) == applied_range(ACTIVITY, period), period


def test_30_days_means_exactly_30_days_not_a_calendar_month():
    assert applied_range(OVERVIEW, "30d")["days"] == 30


def test_nothing_sent_still_means_the_last_7_days():
    response = client.get(OVERVIEW)

    assert response.status_code == 200
    assert response.json()["meta"]["applied_range"]["days"] == 7


def test_a_period_and_custom_dates_together_are_refused():
    response = client.get(OVERVIEW, params={"period": "30d", "start": "2026-12-01", "end": "2026-12-10"})

    assert response.status_code == 422
    assert "not both" in response.json()["detail"]


def test_an_unknown_period_is_refused():
    assert client.get(OVERVIEW, params={"period": "1m"}).status_code == 422