"""Repository interface between data sources and FlowCandor services.

Today the only implementation is :class:`app.repositories.demo.DemoActivityRepository` (sample data).
Future GitHub/Jira-backed repositories (reading from Supabase PostgreSQL) implement the same protocol, so
the overview service, API and UI do not change when real integrations arrive.
"""

from __future__ import annotations

from typing import Protocol

from app.domain.models import TeamActivity


class ActivityRepository(Protocol):
    def get_team_activity(self, team_id: str) -> TeamActivity | None:
        """Return the team's activity, or ``None`` if this repository has no such team.

        Implementations must only ever return data belonging to ``team_id`` (tenant isolation).
        """
        ...
