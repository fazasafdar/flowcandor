"""Tests for recording who merged each pull request."""

from datetime import datetime, timezone

import pytest

from app.domain.models import PullRequest


def at(day: int, hour: int = 9) -> datetime:
    """A UTC time on a day in November 2026."""
    return datetime(2026, 11, day, hour, 0, tzinfo=timezone.utc)


def make_pull_request(**extra):
    values = dict(
        number=41,
        title="Fix login error",
        project_key="DEMO",
        opened_at=at(4),
        first_review_at=at(5),
        merged_at=None,
        author_ref="demo-dev-1",
    )
    values.update(extra)
    return PullRequest(**values)


def test_merger_defaults_to_unknown():
    pull_request = make_pull_request(merged_at=at(6))

    assert pull_request.merged_by_ref is None


def test_merger_can_differ_from_author():
    pull_request = make_pull_request(merged_at=at(6), merged_by_ref="demo-dev-3")

    assert pull_request.author_ref == "demo-dev-1"
    assert pull_request.merged_by_ref == "demo-dev-3"


def test_open_pull_request_has_no_merger():
    pull_request = make_pull_request()

    assert pull_request.merged_at is None
    assert pull_request.merged_by_ref is None


def test_merger_without_merge_time_is_rejected():
    with pytest.raises(ValueError, match="merger but no merge time"):
        make_pull_request(merged_by_ref="demo-dev-3")