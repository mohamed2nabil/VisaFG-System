"""Durable task creation, leasing, renewal, and release (T5.3)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from visafg.backend.api.deps import correlation_id, get_db, require_agent, require_owner
from visafg.backend.api.schemas import LeaseIn, ReleaseIn, TaskCancelIn, TaskCreateIn
from visafg.backend.auth import Principal
from visafg.backend.services import tasks as task_service

router = APIRouter(prefix="/api/v1/tasks", tags=["tasks"])


@router.post("")
def create_task(
    payload: TaskCreateIn,
    response: Response,
    session: Session = Depends(get_db),
    principal: Principal = Depends(require_owner),
    cid: str | None = Depends(correlation_id),
) -> dict:
    task, created = task_service.create_task(
        session,
        principal,
        request_id=payload.request_id,
        kind=payload.kind,
        idempotency_key=payload.idempotency_key,
        payload=payload.payload,
        correlation_id=cid,
    )
    response.status_code = 201 if created else 200
    return {"created": created, "task": task_service.serialize_task(task)}


@router.get("")
def list_tasks(
    state: str | None = Query(default=None),
    request_id: str | None = Query(default=None),
    session: Session = Depends(get_db),
    principal: Principal = Depends(require_owner),
) -> dict:
    tasks = task_service.list_tasks(session, state=state, request_id=request_id)
    return {"items": [task_service.serialize_task(task) for task in tasks], "count": len(tasks)}


@router.post("/lease")
def lease_task(
    payload: LeaseIn,
    session: Session = Depends(get_db),
    principal: Principal = Depends(require_agent),
) -> dict:
    task = task_service.lease_task(session, principal, lease_seconds=payload.lease_seconds)
    return {"task": task_service.serialize_task(task) if task else None}


@router.get("/{task_id}")
def get_task(
    task_id: str,
    session: Session = Depends(get_db),
    principal: Principal = Depends(require_owner),
) -> dict:
    return task_service.serialize_task(task_service.load_task(session, task_id))


@router.post("/{task_id}/lease")
def renew_lease(
    task_id: str,
    payload: LeaseIn,
    session: Session = Depends(get_db),
    principal: Principal = Depends(require_agent),
) -> dict:
    task = task_service.renew_lease(session, principal, task_id, lease_seconds=payload.lease_seconds)
    return task_service.serialize_task(task)


@router.post("/{task_id}/release")
def release_task(
    task_id: str,
    payload: ReleaseIn,
    session: Session = Depends(get_db),
    principal: Principal = Depends(require_agent),
    cid: str | None = Depends(correlation_id),
) -> dict:
    task = task_service.release_task(
        session,
        principal,
        task_id,
        outcome=payload.outcome,
        error_code=payload.error_code,
        correlation_id=cid,
    )
    return task_service.serialize_task(task)


@router.post("/{task_id}/cancel")
def cancel_task(
    task_id: str,
    payload: TaskCancelIn,
    session: Session = Depends(get_db),
    principal: Principal = Depends(require_owner),
    cid: str | None = Depends(correlation_id),
) -> dict:
    task = task_service.load_task(session, task_id)
    task = task_service.cancel_task(
        session,
        principal,
        task,
        reason=payload.reason,
        correlation_id=cid,
    )
    return task_service.serialize_task(task)
