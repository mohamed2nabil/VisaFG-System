"""Agent enrollment, heartbeat, listing, and revocation (T5.1–T5.2)."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from visafg.backend.api.deps import correlation_id, get_db, require_agent, require_owner
from visafg.backend.api.schemas import AgentEnrollIn, EnrollmentCodeIn, HeartbeatIn
from visafg.backend.auth import Principal
from visafg.backend.services import agents as agent_service

router = APIRouter(prefix="/api/v1/agents", tags=["agents"])


@router.post("/enrollment-codes", status_code=201)
def create_enrollment_code(
    payload: EnrollmentCodeIn,
    session: Session = Depends(get_db),
    principal: Principal = Depends(require_owner),
    cid: str | None = Depends(correlation_id),
) -> dict:
    raw_code, row = agent_service.create_enrollment_code(
        session,
        principal,
        ttl_seconds=payload.expires_in_seconds,
        purpose=payload.purpose,
        correlation_id=cid,
    )
    return {
        "code": raw_code,
        "purpose": row.purpose,
        "expires_at": row.expires_at.isoformat(),
    }


@router.post("/enroll", status_code=201)
def enroll_agent(
    payload: AgentEnrollIn,
    session: Session = Depends(get_db),
    cid: str | None = Depends(correlation_id),
) -> dict:
    agent, raw_token = agent_service.enroll_agent(
        session,
        code=payload.code,
        name=payload.name,
        capabilities=payload.capabilities,
        correlation_id=cid,
    )
    return {"agent": agent_service.serialize_agent(agent), "token": raw_token}


@router.post("/heartbeat")
def heartbeat(
    payload: HeartbeatIn,
    session: Session = Depends(get_db),
    principal: Principal = Depends(require_agent),
) -> dict:
    agent = agent_service.heartbeat(
        session, principal, state=payload.state, capabilities=payload.capabilities
    )
    return {"status": "ok", "agent": agent_service.serialize_agent(agent)}


@router.get("")
def list_agents(
    session: Session = Depends(get_db),
    principal: Principal = Depends(require_owner),
) -> dict:
    agents = agent_service.list_agents(session)
    return {
        "items": [agent_service.serialize_agent(agent) for agent in agents],
        "count": len(agents),
    }


@router.get("/{agent_id}")
def get_agent(
    agent_id: str,
    session: Session = Depends(get_db),
    principal: Principal = Depends(require_owner),
) -> dict:
    return agent_service.serialize_agent(agent_service.load_agent(session, agent_id))


@router.post("/{agent_id}/revoke")
def revoke_agent(
    agent_id: str,
    session: Session = Depends(get_db),
    principal: Principal = Depends(require_owner),
    cid: str | None = Depends(correlation_id),
) -> dict:
    agent = agent_service.load_agent(session, agent_id)
    agent_service.revoke_agent(session, principal, agent, correlation_id=cid)
    return agent_service.serialize_agent(agent)


@router.post("/{agent_id}/stop-work")
def stop_agent_work(
    agent_id: str,
    session: Session = Depends(get_db),
    principal: Principal = Depends(require_owner),
    cid: str | None = Depends(correlation_id),
) -> dict:
    """Owner control: cancel the tasks this agent currently holds (T9.2)."""
    agent = agent_service.load_agent(session, agent_id)
    cancelled = agent_service.stop_work(session, principal, agent, correlation_id=cid)
    return {"agent": agent_service.serialize_agent(agent), "cancelled_tasks": cancelled}


@router.delete("/{agent_id}")
def delete_agent(
    agent_id: str,
    session: Session = Depends(get_db),
    principal: Principal = Depends(require_owner),
    cid: str | None = Depends(correlation_id),
) -> dict:
    """Permanently delete a revoked agent from the system."""
    agent = agent_service.load_agent(session, agent_id)
    agent_service.delete_agent(session, principal, agent, correlation_id=cid)
    return {"deleted": True, "agent_id": agent_id}
