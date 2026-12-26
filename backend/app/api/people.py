"""People (individual activity) API: the CEO's selector list and one person's activity."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Callable

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.overview import get_activity_repository, get_clock
from app.api.people_schemas import (
        ActivityRecordItem,
    CurrentWorkSummary,
    MedianFigureItem,
    OpenTicketItem,
    PeopleMeta,
    PeopleResponse,
    PeriodCode,
    PersonActivityMeta,
    PersonActivityResponse,
    PersonOption,
    PersonSummary,
    RecordsPage,
    ReviewTurnaroundItem,
    StillWaitingItem,
)

from app.api.schemas import AppliedRange, AvailableRange, DataSource
from app.repositories.base import ActivityRepository
from app.services.person_activity import (
    build_records,
    current_work,
    paginate,
    records_in_window,
    summarize,
)
from app.services.reporting_window import HISTORY_LIMIT_MONTHS, InvalidDateRange, resolve_period
from app.services.review_turnaround import review_turnaround
router = APIRouter(prefix="/api/v1", tags=["people"])


def _hours(duration: timedelta | None) -> float | None:
    """A length of time in hours, or None when there is nothing to measure."""
    return None if duration is None else duration.total_seconds() / 3600


router = APIRouter(prefix="/api/v1", tags=["people"])


@router.get("/teams/{team_id}/people", response_model=PeopleResponse)
def list_people(
    team_id: str,
    repository: ActivityRepository = Depends(get_activity_repository),
) -> PeopleResponse:
    """Confirmed people for the CEO's selector, sorted by name. No activity numbers."""
    activity = repository.get_team_activity(team_id)
    if activity is None:
        raise HTTPException(status_code=404, detail="Team not found.")
    source = activity.data_source
    return PeopleResponse(
        meta=PeopleMeta(
            team_id=activity.team_id,
            team_name=activity.team_name,
            data_source=DataSource(kind=source.kind, label=source.label, disclaimer=source.disclaimer),
        ),
        people=[
            PersonOption(ref=person.ref, display_name=person.display_name)
            for person in activity.selectable_people()
        ],
    )


@router.get("/teams/{team_id}/people/{person_ref}/activity", response_model=PersonActivityResponse)
def get_person_activity(
    team_id: str,
    person_ref: str,
    period: PeriodCode = Query("7d", description="Approved period: 7d, 14d, 30d, 3m, 6m or 12m"),
    page: int = Query(1, ge=1, description="Page of records, 50 per page, starting at 1"),
    repository: ActivityRepository = Depends(get_activity_repository),
    clock: Callable[[], datetime] = Depends(get_clock),
) -> PersonActivityResponse:
    """One confirmed person's GitHub and Jira activity for one period. Facts only: no scores or ratings."""
    activity = repository.get_team_activity(team_id)
    if activity is None:
        raise HTTPException(status_code=404, detail="Team not found.")
    person = next((p for p in activity.selectable_people() if p.ref == person_ref), None)
    if person is None:
        raise HTTPException(status_code=404, detail="Person not found.")

    try:
        window = resolve_period(
            period,
            timezone_name=activity.timezone,
            connected_on=activity.connected_on,
            last_sync_utc=activity.last_successful_sync_at,
        )
    except InvalidDateRange as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    # One list of records feeds both the numbers and the evidence, so they can never disagree.
    records = records_in_window(build_records(activity, person.ref), window)
    counts = summarize(records)
    record_page = paginate(records, page)
    work = current_work(activity, person.ref)
    turnaround = review_turnaround(
        activity.pull_requests,
        person.ref,
        start=window.start_utc,
        end=window.end_utc,
        as_of=activity.last_successful_sync_at,
    )
    source = activity.data_source

    return PersonActivityResponse(
        meta=PersonActivityMeta(
            team_id=activity.team_id,
            timezone=activity.timezone,
            data_source=DataSource(kind=source.kind, label=source.label, disclaimer=source.disclaimer),
            period=period,
            available_range=AvailableRange(
                earliest=window.earliest_available,
                latest=window.latest_available,
                connected_on=activity.connected_on,
                history_limit_months=HISTORY_LIMIT_MONTHS,
            ),
            applied_range=AppliedRange(
                start=window.start,
                end=window.end,
                days=window.days,
                adjusted=window.adjusted,
                notes=list(window.notes),
            ),
            last_successful_sync_at=activity.last_successful_sync_at,
            generated_at=clock(),
        ),
        person=PersonOption(ref=person.ref, display_name=person.display_name),
        summary=PersonSummary(**vars(counts)),
        current_work=CurrentWorkSummary(
            as_of=work.as_of,
            outstanding_tickets=work.outstanding_tickets,
            work_in_progress=work.work_in_progress,
            open_tickets=[
                OpenTicketItem(
                    key=ticket.key,
                    title=ticket.title,
                    project_key=ticket.project_key,
                    status=ticket.status,
                    status_label=ticket.status_label,
                    in_status_since=ticket.in_status_since,
                )
                for ticket in work.open_tickets
            ],
        ),
        review_turnaround=ReviewTurnaroundItem(
            waiting_for_review=MedianFigureItem(**vars(turnaround.waiting_for_review)),
            giving_reviews=MedianFigureItem(**vars(turnaround.giving_reviews)),
            still_waiting=StillWaitingItem(
                count=turnaround.still_waiting.count,
                oldest_wait_hours=_hours(turnaround.still_waiting.oldest_wait),
            ),
        ),
        records=RecordsPage(
            page=record_page.page,
            page_size=record_page.page_size,
            total_records=record_page.total_records,
            total_pages=record_page.total_pages,
            items=[
                ActivityRecordItem(
                    occurred_at=record.occurred_at,
                    source=record.source,
                    kind=record.kind,
                    reference=record.reference,
                    title=record.title,
                    project_key=record.project_key,
                    status=record.status,
                    person_part=record.person_part,
                )
                for record in record_page.records
            ],
        ),
    )