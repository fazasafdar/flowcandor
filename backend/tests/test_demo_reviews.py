"""Tests for sample PR reviews and who merged (sample-data simulation rules)."""

from datetime import datetime, timezone

from app.domain.models import ReviewResult
from app.repositories.demo import generate_demo_activity

NOW = datetime(2026, 11, 30, 3, 0, tzinfo=timezone.utc)  # 08:00 in Karachi, after the 05:00 sync

DEVELOPERS = {"demo-dev-1", "demo-dev-2", "demo-dev-3", "demo-dev-4", "demo-dev-5"}


def test_review_matches_first_review_time():
    team = generate_demo_activity(NOW)

    for pull_request in team.pull_requests:
        if pull_request.first_review_at is None:
            assert pull_request.reviews == ()
        else:
            assert len(pull_request.reviews) == 1
            assert pull_request.reviews[0].submitted_at == pull_request.first_review_at


def test_reviewer_is_another_developer():
    team = generate_demo_activity(NOW)

    for pull_request in team.pull_requests:
        for review in pull_request.reviews:
            assert review.reviewer_ref in DEVELOPERS
            assert review.reviewer_ref != pull_request.author_ref


def test_merged_pull_requests_are_approved_and_merged_by_the_reviewer():
    team = generate_demo_activity(NOW)

    for pull_request in team.pull_requests:
        if pull_request.merged_at is not None:
            assert pull_request.reviews[0].result == ReviewResult.APPROVED
            assert pull_request.merged_by_ref == pull_request.reviews[0].reviewer_ref


def test_open_reviewed_pull_requests_are_not_approved_and_have_no_merger():
    team = generate_demo_activity(NOW)

    for pull_request in team.pull_requests:
        if pull_request.merged_at is None and pull_request.reviews:
            assert pull_request.reviews[0].result in (ReviewResult.COMMENTED, ReviewResult.CHANGES_REQUESTED)
            assert pull_request.merged_by_ref is None


def test_sample_data_shows_every_kind_of_pull_request():
    team = generate_demo_activity(NOW)

    merged = [pr for pr in team.pull_requests if pr.merged_at is not None]
    open_reviewed = [pr for pr in team.pull_requests if pr.merged_at is None and pr.reviews]
    waiting = [pr for pr in team.pull_requests if not pr.reviews]

    assert merged and open_reviewed and waiting


def test_pull_requests_are_the_same_every_time():
    first = generate_demo_activity(NOW)
    second = generate_demo_activity(NOW)

    assert first.pull_requests == second.pull_requests