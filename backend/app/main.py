"""FlowCandor API (client preview).

Run locally from the ``backend`` folder:
    .venv\\Scripts\\python -m uvicorn app.main:app --port 8000
"""

from __future__ import annotations

from fastapi import FastAPI

from app.api.overview import router as overview_router

from app.api.people import router as people_router


def create_app() -> FastAPI:
    app = FastAPI(
        title="FlowCandor API",
        version="0.1.0",
        summary="Client preview. Serves generated sample data only; no external services are connected.",
    )

    @app.get("/api/health", tags=["health"])
    def health() -> dict[str, str]:
        return {"status": "ok", "data_source": "demo"}

    app.include_router(overview_router)
    app.include_router(people_router)
    return app


app = create_app()
