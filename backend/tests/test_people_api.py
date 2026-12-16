"""Tests for the People selector endpoint."""

import typing

import pytest

from app.api.people_schemas import PeriodCode
from app.services.reporting_window import PERIOD_DAYS

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

SAMPLE_TEAM = {"demo-dev-1", "demo-dev-2", "demo-dev-3", "demo-dev-4", "demo-dev-5", "demo-qa-1", "demo-qa-2"}


def test_people_list_is_the_confirmed_sample_team():
    response = client.get("/api/v1/teams/demo-team/people")

    assert response.status_code == 200
    assert {person["ref"] for person in response.json()["people"]} == SAMPLE_TEAM


def test_people_are_sorted_by_name():
    names = [person["display_name"] for person in client.get("/api/v1/teams/demo-team/people").json()["people"]]

    assert names == sorted(names, key=str.casefold)


def test_the_list_carries_names_only_and_no_activity_numbers():
    people = client.get("/api/v1/teams/demo-team/people").json()["people"]

    assert all(set(person) == {"ref", "display_name"} for person in people)


def test_the_list_is_labelled_as_sample_data():
    meta = client.get("/api/v1/teams/demo-team/people").json()["meta"]

    assert meta["data_source"]["kind"] == "demo"


def test_an_unknown_team_is_404():
    assert client.get("/api/v1/teams/no-such-team/people").status_code == 404


ACTIVITY = "/api/v1/teams/demo-team/people/demo-dev-1/activity"


def all_records(period: str) -> tuple[dict, list[dict]]:
    """Fetch page 1 and every following page. Returns the first response and every record."""
    first = client.get(ACTIVITY, params={"period": period}).json()
    items = list(first["records"]["items"])
    for page in range(2, first["records"]["total_pages"] + 1):
        items += client.get(ACTIVITY, params={"period": period, "page": page}).json()["records"]["items"]
    return first, items


def test_period_codes_match_the_approved_periods():
    assert set(typing.get_args(PeriodCode)) == set(PERIOD_DAYS)


def test_activity_is_labelled_as_sample_data_and_covers_the_exact_days():
    body = client.get(ACTIVITY, params={"period": "30d"}).json()

    assert body["meta"]["data_source"]["kind"] == "demo"
    assert body["meta"]["period"] == "30d"
    assert body["meta"]["applied_range"]["days"] == 30
    assert body["person"]["ref"] == "demo-dev-1"


def test_summary_counts_match_all_the_records():
    body, items = all_records("12m")

    def count(kind: str) -> int:
        return len([item for item in items if item["kind"] == kind])

    assert body["records"]["total_records"] == len(items)
    assert body["summary"]["commits"] == count("commit")
    assert body["summary"]["pushes"] == count("push")
    assert body["summary"]["prs_opened"] == count("pr_opened")
    assert body["summary"]["reviews_submitted"] == count("pr_review")
    assert body["summary"]["tickets_created"] == count("ticket_created")


def test_records_come_at_most_50_per_page():
    records = client.get(ACTIVITY, params={"period": "12m"}).json()["records"]

    assert records["page_size"] == 50
    assert len(records["items"]) == min(50, records["total_records"])


def test_an_unknown_person_is_404():
    response = client.get("/api/v1/teams/demo-team/people/no-such-person/activity")

    assert response.status_code == 404


def test_activity_for_an_unknown_team_is_404():
    response = client.get("/api/v1/teams/no-such-team/people/demo-dev-1/activity")

    assert response.status_code == 404


@pytest.mark.parametrize("params", [{"period": "5m"}, {"page": 0}])
def test_invalid_period_or_page_is_422(params):
    assert client.get(ACTIVITY, params=params).status_code == 422    