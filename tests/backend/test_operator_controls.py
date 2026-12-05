"""T9.2 — operator controls: pause/resume/cancel/revoke/stop with owner authorization."""
from __future__ import annotations

from sqlalchemy import func, select

from visafg.backend.models import Applicant, AuditEvent


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _audit_count(session_factory, action: str, object_id: str | None = None, actor_kind: str = "operator") -> int:
    with session_factory() as session:
        statement = select(func.count()).select_from(AuditEvent).where(
            AuditEvent.action == action,
            AuditEvent.actor_type == actor_kind,
        )
        if object_id:
            statement = statement.where(AuditEvent.object_id == object_id)
        return session.scalar(statement) or 0


def _create_task(auth_client, request_id: str, key: str) -> dict:
    response = auth_client.post(
        "/api/v1/tasks",
        json={"request_id": request_id, "kind": "prepare", "idempotency_key": key},
    )
    assert response.status_code == 201, response.text
    return response.json()["task"]


def test_anonymous_and_agent_callers_cannot_operate(
    auth_client, anonymous_client, make_request, enroll_agent
):
    """Owner-only endpoints must reject both anonymous and agent-scoped callers."""
    request = make_request("op-anon-request")
    agent, token = enroll_agent("Op Agent")

    # These operator controls are owner-only: they must reject both anon and agent auth.
    owner_only_targets = [
        f"/api/v1/requests/{request['id']}/pause",
        f"/api/v1/requests/{request['id']}/resume",
        f"/api/v1/requests/{request['id']}/cancel",
        f"/api/v1/agents/{agent['id']}/revoke",
        f"/api/v1/agents/{agent['id']}/stop-work",
    ]
    for url in owner_only_targets:
        anonymous = anonymous_client.post(url, json={})
        assert anonymous.status_code == 401, f"{url} anonymous"
        agent_scoped = anonymous_client.post(url, headers=_auth(token), json={})
        assert agent_scoped.status_code == 401, f"{url} agent-scoped"


def test_pause_resume_cancel_are_idempotent_and_audited(
    auth_client, make_request, session_factory
):
    request = make_request("op-idempotent")
    request_id = request["id"]
    assert auth_client.post(
        f"/api/v1/requests/{request_id}/transition", json={"to": "ready"}
    ).status_code == 200

    # Pausing: first call transitions, second is idempotent (no new audit).
    assert auth_client.post(f"/api/v1/requests/{request_id}/pause").json()["status"] == "paused"
    pause_count_first = _audit_count(session_factory, "request.transition", request_id)
    assert auth_client.post(f"/api/v1/requests/{request_id}/pause").status_code == 200
    # Idempotent: audit count doesn't increase.
    assert _audit_count(session_factory, "request.transition", request_id) == pause_count_first

    # Resuming: first transitions, second is idempotent.
    assert auth_client.post(f"/api/v1/requests/{request_id}/resume").json()["status"] == "ready"
    resume_count_first = _audit_count(session_factory, "request.transition", request_id)
    assert auth_client.post(f"/api/v1/requests/{request_id}/resume").status_code == 200
    assert _audit_count(session_factory, "request.transition", request_id) == resume_count_first

    # Cancelling: first transitions, second is idempotent.
    assert auth_client.post(f"/api/v1/requests/{request_id}/cancel").json()["status"] == "cancelled"
    cancel_count_first = _audit_count(session_factory, "request.transition", request_id)
    assert auth_client.post(f"/api/v1/requests/{request_id}/cancel").status_code == 200
    assert _audit_count(session_factory, "request.transition", request_id) == cancel_count_first

    # Pausing a terminal request is still rejected.
    rejected = auth_client.post(f"/api/v1/requests/{request_id}/pause")
    assert rejected.status_code == 409
    assert rejected.json()["error"]["code"] == "INVALID_STATE_TRANSITION"


def test_invalid_transitions_still_rejected(auth_client, make_request):
    request = make_request("op-invalid")
    # draft may not be paused.
    paused = auth_client.post(f"/api/v1/requests/{request['id']}/pause")
    assert paused.status_code == 409
    assert paused.json()["error"]["code"] == "INVALID_STATE_TRANSITION"
    # Cancelling a draft is explicit and terminal.
    assert auth_client.post(f"/api/v1/requests/{request['id']}/cancel").status_code == 200


def test_cancelling_keeps_applicant_data(auth_client, make_request, session_factory):
    request = make_request("op-cancel-data", count=2)
    assert auth_client.post(f"/api/v1/requests/{request['id']}/cancel").json()["status"] == "cancelled"

    fetched = auth_client.get(f"/api/v1/requests/{request['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["status"] == "cancelled"
    assert len(fetched.json()["applicants"]) == 2
    with session_factory() as session:
        rows = list(
            session.scalars(select(Applicant).where(Applicant.request_id == request["id"]))
        )
    assert len(rows) == 2


def test_revoke_is_idempotent_and_blocks_the_agent(
    auth_client, anonymous_client, enroll_agent, session_factory
):
    agent, token = enroll_agent("Revoke Agent")
    first = auth_client.post(f"/api/v1/agents/{agent['id']}/revoke")
    assert first.status_code == 200
    assert first.json()["status"] == "revoked"

    # The agent's next call is rejected.
    heartbeat = anonymous_client.post(
        "/api/v1/agents/heartbeat", headers=_auth(token), json={"state": "running"}
    )
    assert heartbeat.status_code == 403
    assert heartbeat.json()["error"]["code"] == "AGENT_REVOKED"

    # Re-revoking is a no-op: still exactly one audit event.
    assert auth_client.post(f"/api/v1/agents/{agent['id']}/revoke").status_code == 200
    assert _audit_count(session_factory, "agent.revoke", agent["id"]) == 1


def test_stop_work_cancels_only_the_target_agent_tasks(
    auth_client, anonymous_client, make_request, enroll_agent, session_factory
):
    first = make_request("op-stop-first")
    second = make_request("op-stop-second")
    task_a = _create_task(auth_client, first["id"], "op-stop-a")
    task_b = _create_task(auth_client, second["id"], "op-stop-b")
    agent_a, token_a = enroll_agent("Stop Agent A")
    agent_b, token_b = enroll_agent("Stop Agent B")

    # Need to create separate owner sessions for each agent's lease.
    # We use anonymous_client with bearer token to simulate agent making the call.
    lease_a = anonymous_client.post(
        f"/api/v1/tasks/lease", headers=_auth(token_a), json={}
    )
    assert lease_a.status_code == 200, lease_a.text
    assert lease_a.json()["task"] is not None

    lease_b = anonymous_client.post(
        f"/api/v1/tasks/lease", headers=_auth(token_b), json={}
    )
    assert lease_b.status_code == 200, lease_b.text
    assert lease_b.json()["task"] is not None

    stop = auth_client.post(f"/api/v1/agents/{agent_a['id']}/stop-work")
    assert stop.status_code == 200
    assert stop.json()["cancelled_tasks"] == 1

    task_a_now = auth_client.get(f"/api/v1/tasks/{task_a['id']}").json()
    assert task_a_now["state"] == "cancelled"
    assert task_a_now["last_error_code"] == "agent_stop_work"

    # The other agent's lease and other request's work are untouched.
    task_b_now = auth_client.get(f"/api/v1/tasks/{task_b['id']}").json()
    assert task_b_now["state"] == "leased"

    # Re-stopping is a no-op.
    assert auth_client.post(f"/api/v1/agents/{agent_a['id']}/stop-work").json()["cancelled_tasks"] == 0
    assert _audit_count(session_factory, "agent.stop_work", agent_a["id"]) == 1


def test_operator_actions_are_audited(
    auth_client, make_request, enroll_agent, session_factory, anonymous_client
):
    """Verify that owner-level operations are recorded in the audit trail."""
    request = make_request("op-audit")
    agent, token = enroll_agent("Audit Agent")
    task = _create_task(auth_client, request["id"], "op-audit-task")

    # Need to lease the task for stop-work to have an effect
    lease = anonymous_client.post(f"/api/v1/tasks/lease", headers=_auth(token), json={})
    assert lease.status_code == 200
    leased_task = lease.json()["task"]
    assert leased_task is not None

    # Stop the agent's work first (this should cancel the leased task and record agent.stop_work)
    assert auth_client.post(f"/api/v1/agents/{agent['id']}/stop-work").status_code == 200

    # Now cancel a different task directly (to verify task.cancel audit)
    task_to_cancel = _create_task(auth_client, request["id"], "op-audit-task-2")
    assert auth_client.post(f"/api/v1/tasks/{task_to_cancel['id']}/cancel", json={"reason": "operator_stop"}).status_code == 200

    # Revoke the agent
    assert auth_client.post(f"/api/v1/agents/{agent['id']}/revoke").status_code == 200

    with session_factory() as session:
        actions = [
            event.action
            for event in session.scalars(
                select(AuditEvent).where(AuditEvent.actor_type == "operator")
            )
        ]
    assert "task.cancel" in actions
    assert "agent.stop_work" in actions
    assert "agent.revoke" in actions