from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Callable

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.schemas import OverviewResponse
from app.repositories.base import ActivityRepository
from app.repositories.demo import DemoActivityRepository
from app.services.overview import build_overview
from app.services.reporting_window import InvalidDateRange, resolve_window

router = APIRouter(prefix="/api/v1", tags=["overview"])

# The client preview is wired to sample data. A GitHub/Jira-backed repository replaces this dependency later.
_repository: ActivityRepository = DemoActivityRepository()


def get_activity_repository() -> ActivityRepository:
    return _repository


def get_clock() -> Callable[[], datetime]:
    return lambda: datetime.now(timezone.utc)


@router.get("/teams/{team_id}/overview", response_model=OverviewResponse)
def get_team_overview(
    team_id: str,
    start: date | None = Query(None, description="First day (inclusive), in the organization's reporting timezone"),
    end: date | None = Query(None, description="Last day (inclusive), in the organization's reporting timezone"),
    repository: ActivityRepository = Depends(get_activity_repository),
    clock: Callable[[], datetime] = Depends(get_clock),
) -> OverviewResponse:
    activity = repository.get_team_activity(team_id)
    if activity is None:
        raise HTTPException(status_code=404, detail="Team not found.")
    try:
        window = resolve_window(
            start,
            end,
            timezone_name=activity.timezone,
            connected_on=activity.connected_on,
            last_sync_utc=activity.last_successful_sync_at,
        )
    except InvalidDateRange as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return build_overview(activity, window, generated_at=clock())
