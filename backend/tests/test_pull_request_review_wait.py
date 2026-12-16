"""Tests for the review-waiting facts on PullRequest (approved 2026-12-07)."""

from datetime import datetime, timezone

import pytest

from app.domain.models import PullRequest, ReviewRequest

# Fixed times, always in UTC, so the tests give the same result on any day and any computer.
OPENED = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)
READY = datetime(2026, 12, 2, 14, 30, tzinfo=timezone.utc)


def make_pull_request(**changes) -> PullRequest:
    """Build a sample pull request. Pass keyword arguments to change any field."""
    values = {
        "number": 101,
        "title": "Demo pull request",
        "project_key": "DEMO",
        "opened_at": OPENED,
        "first_review_at": None,
        "merged_at": None,
        "author_ref": "demo-dev-1",
    }
    values.update(changes)
    return PullRequest(**values)


def test_new_fields_have_safe_defaults():
    pull_request = make_pull_request()

    assert pull_request.is_draft is False
    assert pull_request.ready_for_review_at is None
    assert pull_request.review_requests == ()


def test_never_draft_waits_from_opened_time():
    pull_request = make_pull_request()

    assert pull_request.review_wait_started_at() == OPENED


def test_left_draft_waits_from_ready_time():
    pull_request = make_pull_request(ready_for_review_at=READY)

    assert pull_request.review_wait_started_at() == READY


def test_draft_is_not_waiting():
    # Also covers a pull request that was ready once and was turned back into a draft.
    pull_request = make_pull_request(is_draft=True, ready_for_review_at=READY)

    assert pull_request.review_wait_started_at() is None


def test_ready_at_same_moment_as_opened_is_allowed():
    pull_request = make_pull_request(ready_for_review_at=OPENED)

    assert pull_request.review_wait_started_at() == OPENED


def test_ready_before_opened_is_rejected():
    too_early = datetime(2026, 11, 30, 9, 0, tzinfo=timezone.utc)

    with pytest.raises(ValueError, match="ready for review before it was opened"):
        make_pull_request(ready_for_review_at=too_early)


def test_every_review_request_is_kept():
    first = ReviewRequest(requested_at=READY, reviewer_ref="demo-dev-2", requested_by_ref="demo-dev-1")
    again = ReviewRequest(
        requested_at=datetime(2026, 12, 3, 10, 0, tzinfo=timezone.utc),
        reviewer_ref="demo-dev-2",
        requested_by_ref="demo-dev-1",
    )

    pull_request = make_pull_request(review_requests=(first, again))

    assert pull_request.review_requests == (first, again)