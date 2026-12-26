"""Tests for the review turnaround calculations, on small hand-made pull requests."""

from datetime import datetime, timedelta, timezone

from app.domain.models import PullRequest, Review, ReviewRequest, ReviewResult
from app.services.review_turnaround import (
    median_figure,
    review_turnaround,
    still_waiting,
    time_to_review_when_asked,
    wait_for_first_review,
)

T0 = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)


def at(hours: float) -> datetime:
    """A moment this many hours after T0."""
    return T0 + timedelta(hours=hours)


def review(hours: float, reviewer: str | None, result: ReviewResult = ReviewResult.APPROVED) -> Review:
    return Review(submitted_at=at(hours), result=result, reviewer_ref=reviewer)


def request(hours: float, reviewer: str | None) -> ReviewRequest:
    return ReviewRequest(requested_at=at(hours), reviewer_ref=reviewer)


def pr(**changes) -> PullRequest:
    """A pull request by dev-a, opened at T0 and not yet merged. Pass any field to change it."""
    fields = dict(
        number=1,
        title="Example",
        project_key="API",
        opened_at=at(0),
        first_review_at=None,
        merged_at=None,
        author_ref="dev-a",
    )
    fields.update(changes)
    return PullRequest(**fields)


# --- Waiting time for review on their PRs ---


def test_waits_from_opening_to_the_first_review_by_someone_else():
    result = wait_for_first_review(pr(reviews=(review(5, "dev-b"), review(9, "dev-c"))))

    assert result == (at(5), timedelta(hours=5))


def test_the_authors_own_review_does_not_end_the_wait():
    result = wait_for_first_review(pr(reviews=(review(2, "dev-a", ReviewResult.COMMENTED), review(6, "dev-b"))))

    assert result == (at(6), timedelta(hours=6))


def test_the_wait_starts_when_the_pr_left_draft_and_earlier_reviews_do_not_count():
    result = wait_for_first_review(pr(ready_for_review_at=at(10), reviews=(review(4, "dev-b"), review(13, "dev-b"))))

    assert result == (at(13), timedelta(hours=3))


def test_a_draft_is_not_waiting_for_anyone():
    assert wait_for_first_review(pr(is_draft=True, reviews=(review(3, "dev-b"),))) is None


def test_every_review_result_ends_the_wait():
    for result in ReviewResult:
        assert wait_for_first_review(pr(reviews=(review(4, "dev-b", result),))) == (at(4), timedelta(hours=4))


def test_a_review_by_an_unknown_person_is_skipped():
    result = wait_for_first_review(pr(reviews=(review(2, None), review(7, "dev-b"))))

    assert result == (at(7), timedelta(hours=7))


def test_a_pr_with_no_review_yet_has_no_waiting_time_yet():
    assert wait_for_first_review(pr()) is None


# --- Time to give a review when asked ---


def test_the_clock_starts_at_the_first_request_to_that_person():
    result = time_to_review_when_asked(
        pr(review_requests=(request(1, "dev-b"), request(3, "dev-b")), reviews=(review(6, "dev-b"),)),
        "dev-b",
    )

    assert result == (at(6), timedelta(hours=5))


def test_a_review_given_before_being_asked_does_not_count():
    result = time_to_review_when_asked(
        pr(review_requests=(request(4, "dev-b"),), reviews=(review(2, "dev-b"), review(9, "dev-b"))),
        "dev-b",
    )

    assert result == (at(9), timedelta(hours=5))


def test_a_request_to_a_whole_team_counts_for_no_one():
    assert time_to_review_when_asked(pr(review_requests=(request(1, None),), reviews=(review(3, "dev-b"),)), "dev-b") is None


def test_asked_but_not_yet_reviewed_has_no_time_yet():
    assert time_to_review_when_asked(pr(review_requests=(request(1, "dev-b"),)), "dev-b") is None


# --- Median and count ---


def test_the_median_ignores_one_unusually_long_wait():
    figure = median_figure([timedelta(hours=h) for h in (2, 3, 4, 5, 120)])

    assert figure.median_hours == 4
    assert figure.count == 5


def test_an_even_count_takes_the_middle_of_the_two_middle_values():
    assert median_figure([timedelta(hours=2), timedelta(hours=4)]).median_hours == 3


def test_nothing_qualifying_means_no_data_never_zero():
    figure = median_figure([])

    assert figure.median_hours is None
    assert figure.count == 0


# --- One person, one period ---


def test_waiting_time_uses_only_this_persons_prs_reviewed_inside_the_period():
    prs = [
        pr(number=1, reviews=(review(2, "dev-b"),)),  # waited 2 h
        pr(number=2, opened_at=at(1), reviews=(review(5, "dev-b"),)),  # waited 4 h
        pr(number=3, opened_at=at(2), reviews=(review(8, "dev-c"),)),  # waited 6 h
        pr(number=4, reviews=(review(30, "dev-b"),)),  # reviewed after the period ends
        pr(number=5, author_ref="dev-b", reviews=(review(1, "dev-a"),)),  # someone else's PR
    ]

    figure = review_turnaround(prs, "dev-a", start=at(0), end=at(24), as_of=at(48)).waiting_for_review

    assert figure.median_hours == 4
    assert figure.count == 3


def test_the_period_includes_its_start_and_excludes_its_end():
    prs = [
        pr(number=1, reviews=(review(10, "dev-b"),)),  # exactly at the start: counts
        pr(number=2, reviews=(review(20, "dev-b"),)),  # exactly at the end: does not count
    ]

    figure = review_turnaround(prs, "dev-a", start=at(10), end=at(20), as_of=at(48)).waiting_for_review

    assert figure.count == 1


def test_time_to_give_a_review_uses_requests_to_this_person_answered_inside_the_period():
    prs = [
        pr(number=1, review_requests=(request(1, "dev-b"),), reviews=(review(2, "dev-b"),)),  # 1 h
        pr(number=2, review_requests=(request(4, "dev-b"),), reviews=(review(7, "dev-b"),)),  # 3 h
        pr(number=3, review_requests=(request(5, "dev-b"),), reviews=(review(30, "dev-b"),)),  # after the period
    ]

    turnaround = review_turnaround(prs, "dev-b", start=at(0), end=at(24), as_of=at(48))

    assert turnaround.giving_reviews.median_hours == 2
    assert turnaround.giving_reviews.count == 2
    assert turnaround.waiting_for_review.median_hours is None  # dev-b authored none of these


def test_still_waiting_counts_open_ready_prs_with_no_review_from_anyone_else():
    prs = [
        pr(number=1),  # waiting since T0
        pr(number=2, opened_at=at(40)),  # waiting since hour 40
        pr(number=3, reviews=(review(3, "dev-a", ReviewResult.COMMENTED),)),  # only the author has commented
        pr(number=4, is_draft=True),  # a draft is not waiting
        pr(number=5, merged_at=at(10)),  # merged before the sync
        pr(number=6, reviews=(review(3, "dev-b"),)),  # already reviewed by someone else
        pr(number=7, author_ref="dev-b"),  # someone else's PR
    ]

    snapshot = still_waiting(prs, "dev-a", as_of=at(48))

    assert snapshot.count == 3
    assert snapshot.oldest_wait == timedelta(hours=48)


def test_a_person_with_nothing_to_measure_gets_no_data_never_zero():
    turnaround = review_turnaround([], "dev-a", start=at(0), end=at(24), as_of=at(48))

    assert turnaround.waiting_for_review.median_hours is None
    assert turnaround.giving_reviews.median_hours is None
    assert turnaround.still_waiting.count == 0
    assert turnaround.still_waiting.oldest_wait is None    