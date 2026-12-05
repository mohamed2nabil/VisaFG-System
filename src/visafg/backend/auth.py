"""Owner authentication and server-side sessions (D-021).

Passwords are scrypt-hashed. A dashboard cookie carries a random token; only its
SHA-256 hash is persisted, so a database copy cannot be replayed as a login.
"""
from __future__ import annotations

import time
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from visafg.backend.models import Agent, Operator, OwnerSession
from visafg.common import crypto
from visafg.common.errors import ApiError, invalid, unauthorized

OWNER_SCOPE = "owner"
AGENT_SCOPE = "agent"
_LOGIN_LIMIT = 5
_LOGIN_WINDOW_SECONDS = 300
_login_failures: dict[str, deque[float]] = defaultdict(deque)


@dataclass(frozen=True)
class Principal:
    """The authenticated caller behind a request."""

    kind: str
    scope: str
    id: str | None
    operator_id: str | None = None

    @property
    def is_owner(self) -> bool:
        return self.scope == OWNER_SCOPE


def _check_login_rate(username: str) -> None:
    now = time.monotonic()
    attempts = _login_failures[username]
    while attempts and now - attempts[0] > _LOGIN_WINDOW_SECONDS:
        attempts.popleft()
    if len(attempts) >= _LOGIN_LIMIT:
        raise invalid("Too many failed sign-in attempts. Try again later.", "RATE_LIMITED")


def _record_login_failure(username: str) -> None:
    _login_failures[username].append(time.monotonic())


def create_owner(
    session: Session, username: str, password: str, display_name: str | None = None
) -> Operator:
    username = username.strip()
    if not username:
        raise invalid("Username is required.", "INVALID_USERNAME")
    if len(password) < 12:
        raise invalid("Password must be at least 12 characters.", "WEAK_PASSWORD")
    existing = session.scalar(select(Operator).where(Operator.username == username))
    if existing is not None:
        raise invalid("An operator with that username already exists.", "USERNAME_TAKEN")
    operator = Operator(
        id=crypto.new_id(),
        username=username,
        password_hash=crypto.hash_password(password),
        display_name=display_name or username,
    )
    session.add(operator)
    session.flush()
    return operator


def authenticate(session: Session, username: str, password: str) -> Operator | None:
    username = username.strip()
    _check_login_rate(username)
    operator = session.scalar(select(Operator).where(Operator.username == username))
    if operator is None or operator.status != "active":
        _record_login_failure(username)
        return None
    if not crypto.verify_password(password, operator.password_hash):
        _record_login_failure(username)
        return None
    _login_failures.pop(username, None)
    return operator


def start_session(session: Session, operator: Operator, ttl_seconds: int) -> tuple[str, OwnerSession]:
    raw_token = crypto.new_token()
    now = datetime.now(UTC)
    row = OwnerSession(
        id=crypto.new_id(),
        operator_id=operator.id,
        token_hash=crypto.token_hash(raw_token),
        expires_at=now + timedelta(seconds=ttl_seconds),
    )
    session.add(row)
    session.flush()
    return raw_token, row


def resolve_session(session: Session, raw_token: str | None) -> Principal | None:
    if not raw_token:
        return None
    row = session.scalar(select(OwnerSession).where(OwnerSession.token_hash == crypto.token_hash(raw_token)))
    if row is None or row.revoked_at is not None:
        return None
    now = datetime.now(UTC)
    expires_at = row.expires_at
    if expires_at.tzinfo is None:  # SQLite returns naive datetimes; values are stored as UTC.
        expires_at = expires_at.replace(tzinfo=UTC)
    if expires_at <= now:
        return None
    row.last_seen_at = now
    operator = session.get(Operator, row.operator_id)
    if operator is None or operator.status != "active":
        return None
    return Principal(kind="operator", scope=OWNER_SCOPE, id=operator.id, operator_id=operator.id)


def revoke_session(session: Session, raw_token: str | None) -> None:
    if not raw_token:
        return
    row = session.scalar(select(OwnerSession).where(OwnerSession.token_hash == crypto.token_hash(raw_token)))
    if row is not None and row.revoked_at is None:
        row.revoked_at = datetime.now(UTC)


def require_owner(principal: Principal | None) -> Principal:
    if principal is None:
        raise unauthorized()
    if not principal.is_owner:
        raise unauthorized("Owner credentials are required for this operation.")
    return principal


def resolve_agent(session: Session, raw_token: str | None) -> Principal:
    """Authenticate an agent bearer token and reject revoked agents with a distinct code."""
    if not raw_token:
        raise unauthorized("Agent credentials are required.")
    agent = session.scalar(select(Agent).where(Agent.token_hash == crypto.token_hash(raw_token)))
    if agent is None:
        raise unauthorized("Agent credentials are required.")
    if agent.status != "active":
        raise ApiError("AGENT_REVOKED", "This agent has been revoked.", 403)
    return Principal(kind="agent", scope=AGENT_SCOPE, id=agent.id)
