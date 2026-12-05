"""Owner sign-in/out and session introspection."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from visafg.backend import auth
from visafg.backend.api.deps import SESSION_COOKIE, get_db, get_settings, require_owner
from visafg.backend.api.schemas import LoginIn
from visafg.backend.auth import Principal
from visafg.backend.models import Operator
from visafg.common.config import Settings
from visafg.common.errors import unauthorized

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


def _operator_payload(operator) -> dict:
    return {
        "id": operator.id,
        "username": operator.username,
        "display_name": operator.display_name,
    }


@router.post("/login")
def login(
    payload: LoginIn,
    request: Request,
    response: Response,
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    operator = auth.authenticate(session, payload.username, payload.password)
    if operator is None:
        raise unauthorized("Invalid username or password.")
    raw_token, row = auth.start_session(session, operator, settings.session_ttl_seconds)
    response.set_cookie(
        SESSION_COOKIE,
        raw_token,
        max_age=settings.session_ttl_seconds,
        httponly=True,
        samesite="strict",
        secure=request.url.scheme == "https",
        path="/",
    )
    return {"operator": _operator_payload(operator), "expires_at": row.expires_at.isoformat()}


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    session: Session = Depends(get_db),
) -> dict:
    auth.revoke_session(session, request.cookies.get(SESSION_COOKIE))
    response.delete_cookie(SESSION_COOKIE, path="/")
    return {"status": "signed_out"}


@router.get("/me")
def me(principal: Principal = Depends(require_owner), session: Session = Depends(get_db)) -> dict:
    operator = session.get(Operator, principal.id)
    return {"operator": _operator_payload(operator)}
