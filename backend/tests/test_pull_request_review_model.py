"""Tests for recording who reviewed each pull request and what they decided."""

from dataclasses import fields
from datetime import datetime, timezone

import pytest

from app.domain.models import PullRequest, Review, ReviewResult


def at(day: int, hour: int = 9) -> datetime:
    """A UTC time on a day in November 2026."""
    return datetime(2026, 11, day, hour, 0, tzinfo=timezone.utc)


def make_pull_request(**extra):
    return PullRequest(
        number=41,
        title="Fix login error",
        project_key="DEMO",
        opened_at=at(4),
        first_review_at=None,
        merged_at=None,
        author_ref="demo-dev-1",
        **extra,
    )


def test_reviews_default_to_empty():
    pull_request = make_pull_request()

    assert pull_request.reviews == ()


def test_review_records_when_result_and_who():
    review = Review(submitted_at=at(5), result=ReviewResult.APPROVED, reviewer_ref="demo-dev-3")
    pull_request = make_pull_request(reviews=(review,))

    assert pull_request.reviews[0].result == ReviewResult.APPROVED
    assert pull_request.reviews[0].reviewer_ref == "demo-dev-3"
    assert pull_request.reviews[0].submitted_at == at(5)


def test_several_reviews_by_different_people_are_all_kept():
    pull_request = make_pull_request(
        reviews=(
            Review(submitted_at=at(5), result=ReviewResult.CHANGES_REQUESTED, reviewer_ref="demo-dev-3"),
            Review(submitted_at=at(6), result=ReviewResult.COMMENTED, reviewer_ref="demo-qa-1"),
            Review(submitted_at=at(6, 15), result=ReviewResult.APPROVED, reviewer_ref="demo-dev-3"),
        ),
    )

    reviewers = [review.reviewer_ref for review in pull_request.reviews]

    assert reviewers == ["demo-dev-3", "demo-qa-1", "demo-dev-3"]


def test_unknown_review_result_is_rejected():
    with pytest.raises(ValueError):
        ReviewResult("looks fine")


def test_review_never_stores_comment_text():
    stored = {f.name for f in fields(Review)}

    assert stored == {"submitted_at", "result", "reviewer_ref"}