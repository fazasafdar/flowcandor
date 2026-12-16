from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from app.api.overview import get_activity_repository, get_clock
from app.main import create_app
from app.repositories.demo import DEMO_TEAM_ID, DemoActivityRepository

NOW = datetime(2026, 11, 10, 9, 30, tzinfo=ZoneInfo("Asia/Karachi")).astimezone(timezone.utc)
URL = f"/api/v1/teams/{DEMO_TEAM_ID}/overview"


@pytest.fixture
def client():
    app = create_app()
    repository = DemoActivityRepository(clock=lambda: NOW)
    app.dependency_overrides[get_activity_repository] = lambda: repository
    app.dependency_overrides[get_clock] = lambda: (lambda: NOW)
    return TestClient(app)


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok", "data_source": "demo"}


def test_default_overview_is_labelled_sample_data(client):
    response = client.get(URL)
    assert response.status_code == 200
    body = response.json()
    assert body["meta"]["data_source"]["kind"] == "demo"
    assert body["meta"]["timezone"] == "Asia/Karachi"
    assert body["meta"]["applied_range"] == {
        "start": "2026-11-04", "end": "2026-11-10", "days": 7, "adjusted": False, "notes": [],
    }
    assert body["meta"]["last_successful_sync_at"] == "2026-11-10T00:00:00Z"
    assert body["risks"] and body["projects"]


def test_explicit_range_and_granularity(client):
    body = client.get(URL, params={"start": "2026-06-01", "end": "2026-10-31"}).json()
    assert body["meta"]["applied_range"]["days"] == 153
    assert body["series"]["granularity"] == "week"


def test_range_before_connection_is_clamped(client):
    body = client.get(URL, params={"start": "2025-01-01", "end": "2026-11-10"}).json()
    assert body["meta"]["applied_range"]["start"] == body["meta"]["available_range"]["connected_on"]
    assert body["meta"]["applied_range"]["adjusted"] is True


def test_reversed_range_returns_422_with_a_readable_message(client):
    response = client.get(URL, params={"start": "2026-11-09", "end": "2026-11-01"})
    assert response.status_code == 422
    assert "start date" in response.json()["detail"]


def test_malformed_date_returns_422(client):
    assert client.get(URL, params={"start": "yesterday"}).status_code == 422


def test_unknown_team_returns_404(client):
    assert client.get("/api/v1/teams/another-team/overview").status_code == 404


def test_response_contains_no_person_identifiers(client):
    text = client.get(URL, params={"start": "2026-05-01", "end": "2026-11-10"}).text
    for marker in ("sample-developer", "demo-dev", "demo-qa", "Demo Developer", "Demo QA"):
        assert marker not in text
    assert "assignee" not in text and "author" not in text
