"""FastAPI application factory."""
from __future__ import annotations

import logging
import uuid
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session, sessionmaker

from visafg.backend.api import (
    agents_routes,
    audit_routes,
    auth_routes,
    availability_routes,
    batches,
    dashboard_routes,
    health,
    notifications_routes,
    people,
    requests,
    tasks_routes,
)
from visafg.backend.db import make_engine, make_session_factory
from visafg.common.config import Settings
from visafg.common.errors import ApiError

logger = logging.getLogger("visafg.backend")


def create_app(
    settings: Settings | None = None,
    session_factory: sessionmaker[Session] | None = None,
) -> FastAPI:
    settings = settings or Settings.from_env()
    if session_factory is None:
        session_factory = make_session_factory(make_engine(settings.database_url))

    app = FastAPI(
        title="VisaFG Coordination Backend",
        version="0.1.0",
        docs_url=None,
        redoc_url=None,
        openapi_url="/api/v1/openapi.json",
    )
    app.state.settings = settings
    app.state.session_factory = session_factory

    @app.middleware("http")
    async def correlation_middleware(request: Request, call_next):
        correlation_id = request.headers.get("X-Correlation-ID") or str(uuid.uuid4())
        request.state.correlation_id = correlation_id
        response = await call_next(request)
        response.headers["X-Correlation-ID"] = correlation_id
        return response

    @app.exception_handler(ApiError)
    async def handle_api_error(request: Request, exc: ApiError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {"code": exc.code, "message": exc.message, "details": exc.details},
                "correlation_id": getattr(request.state, "correlation_id", None),
            },
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "The request payload is invalid.",
                    "details": jsonable_encoder(exc.errors()),
                },
                "correlation_id": getattr(request.state, "correlation_id", None),
            },
        )

    @app.exception_handler(Exception)
    async def handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
        logger.exception(
            "unhandled backend error",
            extra={"correlation_id": getattr(request.state, "correlation_id", None)},
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "An internal error occurred.",
                    "details": None,
                },
                "correlation_id": getattr(request.state, "correlation_id", None),
            },
        )

    app.include_router(health.router)
    app.include_router(auth_routes.router)
    app.include_router(people.router)
    app.include_router(batches.router)
    app.include_router(requests.router)
    app.include_router(audit_routes.router)
    app.include_router(agents_routes.router)
    app.include_router(tasks_routes.router)
    app.include_router(availability_routes.router)
    app.include_router(notifications_routes.router)
    app.include_router(dashboard_routes.router)

    # Serve the built dashboard (D-029: static files served by the backend) when present;
    # otherwise / answers with a build notice. API routes above always take precedence.
    dist_dir = Path(settings.dashboard_dist)
    if dist_dir.is_dir() and (dist_dir / "index.html").is_file():
        from fastapi.staticfiles import StaticFiles

        app.mount("/", StaticFiles(directory=str(dist_dir), html=True), name="dashboard")
    else:

        @app.get("/")
        def dashboard_not_built() -> dict:
            return {
                "dashboard": "not built",
                "hint": "Build the dashboard with `npm run build` in dashboard/, then restart the backend.",
            }

    return app
