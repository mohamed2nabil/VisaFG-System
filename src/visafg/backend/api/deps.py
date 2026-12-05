"""FastAPI dependencies: database session, settings, principal, correlation ID."""
from __future__ import annotations

from collections.abc import Iterator

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from visafg.backend import auth
from visafg.backend.auth import Principal
from visafg.common.config import Settings

SESSION_COOKIE = "visafg_session"


def get_db(request: Request) -> Iterator[Session]:
    session = request.app.state.session_factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_principal(request: Request, session: Session = Depends(get_db)) -> Principal | None:
    return auth.resolve_session(session, request.cookies.get(SESSION_COOKIE))


def require_owner(principal: Principal | None = Depends(get_principal)) -> Principal:
    return auth.require_owner(principal)


def bearer_token(request: Request) -> str | None:
    header = request.headers.get("Authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        return None
    return token.strip()


def require_agent(request: Request, session: Session = Depends(get_db)) -> Principal:
    return auth.resolve_agent(session, bearer_token(request))


def correlation_id(request: Request) -> str | None:
    return getattr(request.state, "correlation_id", None)
