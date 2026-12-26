"""Tests for the sample review requests and drafts (sample-data rules, approved 2026-12-17)."""

from datetime import datetime, time, timezone

from app.repositories.demo import generate_demo_activity
from app.services.review_turnaround import review_turnaround

NOW = datetime(2026, 12, 14, 6, 0, tzinfo=timezone.utc)
ACTIVITY = generate_demo_activity(NOW)
CUTOFF = ACTIVITY.last_successful_sync_at
PRS = ACTIVITY.pull_requests


def test_every_reviewed_pr_was_requested_from_its_reviewer_by_its_author_before_the_review():
    reviewed = [pr for pr in PRS if pr.reviews]
    assert reviewed
    for pr in reviewed:
        assert len(pr.review_requests) == 1
        request = pr.review_requests[0]
        assert request.reviewer_ref == pr.reviews[0].reviewer_ref
        assert request.requested_by_ref == pr.author_ref
        assert request.requested_at <= pr.reviews[0].submitted_at


def test_no_one_is_asked_to_review_their_own_pr_and_nothing_happens_after_the_sync():
    for pr in PRS:
        for request in pr.review_requests:
            assert request.reviewer_ref != pr.author_ref
            assert request.requested_at < CUTOFF


def test_no_pr_is_still_a_draft_at_the_sync():
    assert not any(pr.is_draft for pr in PRS)


def test_about_one_in_five_prs_started_as_a_draft_and_became_ready_before_its_first_review():
    drafts = [pr for pr in PRS if pr.ready_for_review_at is not None]
    assert 0.1 < len(drafts) / len(PRS) < 0.3
    for pr in drafts:
        assert pr.opened_at <= pr.ready_for_review_at < CUTOFF
        if pr.reviews:
            assert pr.ready_for_review_at < pr.reviews[0].submitted_at


def test_the_sample_is_the_same_every_time():
    again = generate_demo_activity(NOW).pull_requests

    assert [(pr.review_requests, pr.ready_for_review_at) for pr in again] == [
        (pr.review_requests, pr.ready_for_review_at) for pr in PRS
    ]


def test_sample_people_now_have_review_turnaround_figures():
    start = datetime.combine(ACTIVITY.connected_on, time(0), tzinfo=timezone.utc)

    figures = review_turnaround(PRS, "demo-dev-1", start=start, end=CUTOFF, as_of=CUTOFF)

    assert figures.waiting_for_review.count > 0
    assert figures.giving_reviews.count > 0
    assert figures.still_waiting.count >= 1  # the "Payment step: address validation" sample situation