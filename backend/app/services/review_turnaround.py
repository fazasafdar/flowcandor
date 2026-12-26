"""Review turnaround for one person (approved 2026-12-07; detail rules approved 2026-12-17).

Facts only: a median and the number of pull requests or requests it is based on. Nothing here colours,
labels or compares people.

Detail rules:
- Every review result counts as a review (approved, changes requested, commented, dismissed).
- Only reviews at or after the start time end a wait.
- Reviews by an unknown reviewer (None) are skipped, never guessed.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass
from collections.abc import Iterable
from datetime import datetime, timedelta

from app.domain.models import PullRequest


def wait_for_first_review(pr: PullRequest) -> tuple[datetime, timedelta] | None:
    """For one PR: when its first review by someone else happened, and how long the PR had waited.

    None when the PR does not qualify: a draft, an unknown author, or no review by someone else yet.
    """
    started = pr.review_wait_started_at()
    if started is None or pr.author_ref is None:
        return None
    review_times = [
        review.submitted_at
        for review in pr.reviews
        if review.reviewer_ref is not None
        and review.reviewer_ref != pr.author_ref
        and review.submitted_at >= started
    ]
    if not review_times:
        return None
    first = min(review_times)
    return first, first - started


def time_to_review_when_asked(pr: PullRequest, person_ref: str) -> tuple[datetime, timedelta] | None:
    """For one PR and one person: when they first reviewed after being asked, and how long that took.

    The clock starts at the FIRST request to this person on this PR. A request to a whole team has no
    reviewer_ref, so it counts for no one. None when the person was never asked, or has not reviewed since.
    """
    request_times = [request.requested_at for request in pr.review_requests if request.reviewer_ref == person_ref]
    if not request_times:
        return None
    asked = min(request_times)
    review_times = [
        review.submitted_at
        for review in pr.reviews
        if review.reviewer_ref == person_ref and review.submitted_at >= asked
    ]
    if not review_times:
        return None
    first = min(review_times)
    return first, first - asked


@dataclass(frozen=True)
class MedianFigure:
    """A median in hours and how many PRs or requests it is based on.

    median_hours is None when nothing qualified: the screen shows "No data for this period", never 0.
    """

    median_hours: float | None
    count: int


def median_figure(durations: list[timedelta]) -> MedianFigure:
    """The median of a list of waiting times, in hours, with its count."""
    if not durations:
        return MedianFigure(median_hours=None, count=0)
    hours = [duration.total_seconds() / 3600 for duration in durations]
    return MedianFigure(median_hours=statistics.median(hours), count=len(hours))


@dataclass(frozen=True)
class StillWaiting:
    """Snapshot as of the last sync: this person's ready PRs with no review from anyone else yet.

    oldest_wait is None when nothing is waiting.
    """

    count: int
    oldest_wait: timedelta | None


@dataclass(frozen=True)
class ReviewTurnaround:
    """Both review turnaround figures for one person and one period, plus the still-waiting snapshot."""

    waiting_for_review: MedianFigure  # "Waiting time for review on their PRs"
    giving_reviews: MedianFigure  # "Time to give a review when asked"
    still_waiting: StillWaiting


def _in_window(moment: datetime, start: datetime, end: datetime) -> bool:
    """Start included, end excluded: the same rule as the activity records."""
    return start <= moment < end


def review_turnaround(
    pull_requests: Iterable[PullRequest],
    person_ref: str,
    start: datetime,
    end: datetime,
    as_of: datetime,
) -> ReviewTurnaround:
    """Both figures for one person: PRs and requests count when their first review falls in [start, end).

    as_of is the last successful sync, used for the still-waiting snapshot.
    """
    prs = tuple(pull_requests)

    waits: list[timedelta] = []
    for pr in prs:
        if pr.author_ref != person_ref:
            continue
        result = wait_for_first_review(pr)
        if result is None:
            continue
        ended, duration = result
        if _in_window(ended, start, end):
            waits.append(duration)

    given: list[timedelta] = []
    for pr in prs:
        result = time_to_review_when_asked(pr, person_ref)
        if result is None:
            continue
        ended, duration = result
        if _in_window(ended, start, end):
            given.append(duration)

    return ReviewTurnaround(
        waiting_for_review=median_figure(waits),
        giving_reviews=median_figure(given),
        still_waiting=still_waiting(prs, person_ref, as_of),
    )


def still_waiting(pull_requests: Iterable[PullRequest], person_ref: str, as_of: datetime) -> StillWaiting:
    """This person's open, ready-for-review PRs with no review from anyone else, as of the last sync."""
    starts: list[datetime] = []
    for pr in pull_requests:
        if pr.author_ref != person_ref or not pr.is_open_at(as_of):
            continue
        started = pr.review_wait_started_at()
        if started is None or started > as_of:
            continue  # a draft, or not ready yet at the time of the sync
        result = wait_for_first_review(pr)
        if result is not None and result[0] <= as_of:
            continue  # already reviewed by someone else
        starts.append(started)
    if not starts:
        return StillWaiting(count=0, oldest_wait=None)
    return StillWaiting(count=len(starts), oldest_wait=as_of - min(starts))