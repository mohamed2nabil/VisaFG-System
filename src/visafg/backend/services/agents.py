"""Agent enrollment, heartbeat, and revocation (T5.1–T5.2)."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from visafg.backend import audit
from visafg.backend.auth import Principal
from visafg.backend.models import Agent, AgentStatus, EnrollmentCode, Task, TaskState
from visafg.backend.services.tasks import cancel_task
from visafg.common import crypto
from visafg.common.errors import ApiError, conflict, invalid, not_found, unauthorized

SYSTEM = Principal(kind="system", scope="system", id=None)
VALID_STATES = frozenset({"starting", "running", "stopping"})


def create_enrollment_code(
    session: Session,
    principal: Principal,
    *,
    ttl_seconds: int = 900,
    purpose: str = "agent",
    correlation_id: str | None = None,
) -> tuple[str, EnrollmentCode]:
    if ttl_seconds < 30 or ttl_seconds > 86400:
        raise invalid("Enrollment code lifetime must be 30–86400 seconds.", "INVALID_TTL")
    raw_code = crypto.new_token()
    row = EnrollmentCode(
        id=crypto.new_id(),
        code_hash=crypto.token_hash(raw_code),
        purpose=purpose,
        created_by=principal.id,
        expires_at=datetime.now(UTC) + timedelta(seconds=ttl_seconds),
    )
    session.add(row)
    session.flush()
    audit.record(
        session,
        actor=principal,
        action="agent.enrollment_code.create",
        object_type="enrollment_code",
        object_id=row.id,
        correlation_id=correlation_id,
        details={"purpose": purpose},
    )
    return raw_code, row


def enroll_agent(
    session: Session,
    *,
    code: str,
    name: str,
    capabilities: dict | None = None,
    correlation_id: str | None = None,
) -> tuple[Agent, str]:
    if not code.strip():
        raise ApiError("INVALID_ENROLLMENT_CODE", "Enrollment code is invalid.", 401)
    row = session.scalar(
        select(EnrollmentCode).where(EnrollmentCode.code_hash == crypto.token_hash(code.strip()))
    )
    if row is None:
        raise ApiError("INVALID_ENROLLMENT_CODE", "Enrollment code is invalid.", 401)
    if row.purpose != "agent":
        raise invalid("That enrollment code is not for an agent.", "WRONG_ENROLLMENT_PURPOSE")
    if row.used_at is not None:
        raise conflict("That enrollment code has already been used.", "ENROLLMENT_CODE_USED")
    expires_at = row.expires_at if row.expires_at.tzinfo else row.expires_at.replace(tzinfo=UTC)
    if expires_at <= datetime.now(UTC):
        raise ApiError("ENROLLMENT_CODE_EXPIRED", "That enrollment code has expired.", 401)
    clean_name = name.strip()
    if not clean_name:
        raise invalid("An agent name is required.", "INVALID_AGENT_NAME")

    raw_token = crypto.new_token()
    agent = Agent(
        id=crypto.new_id(),
        name=clean_name[:160],
        token_hash=crypto.token_hash(raw_token),
        status=AgentStatus.ACTIVE.value,
        capabilities=capabilities,
        last_state="starting",
    )
    session.add(agent)
    session.flush()
    row.used_at = datetime.now(UTC)
    row.agent_id = agent.id
    session.flush()
    audit.record(
        session,
        actor=SYSTEM,
        action="agent.enroll",
        object_type="agent",
        object_id=agent.id,
        correlation_id=correlation_id,
        details={"name": agent.name},
    )
    return agent, raw_token


def heartbeat(
    session: Session,
    principal: Principal,
    *,
    state: str = "running",
    capabilities: dict | None = None,
) -> Agent:
    if state not in VALID_STATES:
        raise invalid(f"Unknown agent state '{state}'.", "INVALID_AGENT_STATE")
    agent = session.get(Agent, principal.id)
    if agent is None or agent.status != AgentStatus.ACTIVE.value:
        raise unauthorized("Agent credentials are required.")
    agent.last_heartbeat_at = datetime.now(UTC)
    agent.last_state = state
    if capabilities is not None:
        agent.capabilities = capabilities
    session.flush()
    return agent


def revoke_agent(
    session: Session,
    principal: Principal,
    agent: Agent,
    *,
    correlation_id: str | None = None,
) -> Agent:
    if agent.status != AgentStatus.REVOKED.value:
        agent.status = AgentStatus.REVOKED.value
        agent.revoked_at = datetime.now(UTC)
        session.flush()
        audit.record(
            session,
            actor=principal,
            action="agent.revoke",
            object_type="agent",
            object_id=agent.id,
            correlation_id=correlation_id,
        )
    return agent


def stop_work(
    session: Session,
    principal: Principal,
    agent: Agent,
    *,
    correlation_id: str | None = None,
) -> int:
    """Stop the agent's active work: cancel every task the agent currently holds.

    Queued tasks (no lease owner yet) and tasks held by other agents are untouched,
    so no other request or browser session is disturbed. Idempotent: a second call
    cancels nothing and records no audit event.
    """
    held = list(
        session.scalars(
            select(Task).where(
                Task.agent_id == agent.id,
                Task.state.in_([TaskState.LEASED.value, TaskState.RUNNING.value]),
            )
        )
    )
    for task in held:
        cancel_task(
            session,
            principal,
            task,
            reason="agent_stop_work",
            correlation_id=correlation_id,
        )
    if held:
        audit.record(
            session,
            actor=principal,
            action="agent.stop_work",
            object_type="agent",
            object_id=agent.id,
            correlation_id=correlation_id,
            details={"cancelled_tasks": [task.id for task in held]},
        )
    return len(held)


def list_agents(session: Session) -> list[Agent]:
    return list(session.scalars(select(Agent).order_by(Agent.created_at, Agent.id)))


def load_agent(session: Session, agent_id: str) -> Agent:
    agent = session.get(Agent, agent_id)
    if agent is None:
        raise not_found("Agent")
    return agent


def serialize_agent(agent: Agent) -> dict:
    return {
        "id": agent.id,
        "name": agent.name,
        "status": agent.status,
        "capabilities": agent.capabilities,
        "last_state": agent.last_state,
        "last_heartbeat_at": agent.last_heartbeat_at.isoformat() if agent.last_heartbeat_at else None,
        "revoked_at": agent.revoked_at.isoformat() if agent.revoked_at else None,
        "created_at": agent.created_at.isoformat(),
    }


def delete_agent(
    session: Session,
    principal: Principal,
    agent: Agent,
    *,
    correlation_id: str | None = None,
) -> None:
    """Permanently delete a revoked agent from the system.

    Only revoked agents can be deleted. This is a privacy-compliant way to
    remove agent data after it has been revoked.
    """
    if agent.status != AgentStatus.REVOKED.value:
        raise invalid("Only revoked agents can be deleted.", "AGENT_NOT_REVOKED")
    agent_id = agent.id
    session.delete(agent)
    session.flush()
    audit.record(
        session,
        actor=principal,
        action="agent.delete",
        object_type="agent",
        object_id=agent_id,
        correlation_id=correlation_id,
    )
