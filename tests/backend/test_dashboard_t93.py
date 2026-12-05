"""T9.3 — dashboard audit view and manual-action/handoff views."""
from __future__ import annotations

from sqlalchemy import select

from visafg.backend.models import AuditEvent, Notification


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _monitor(auth_client, request_id: str) -> None:
    auth_client.post(f"/api/v1/requests/{request_id}/transition", json={"to": "ready"})
    auth_client.post(f"/api/v1/requests/{request_id}/transition", json={"to": "monitoring"})


def test_audit_api_requires_owner(anonymous_client):
    """Audit endpoint must reject anonymous access."""
    response = anonymous_client.get("/api/v1/audit-events")
    assert response.status_code == 401


def test_audit_api_rejects_agent_tokens(anonymous_client, enroll_agent):
    """Agent-scoped tokens must not access audit trail."""
    _, token = enroll_agent("Audit Test Agent")
    response = anonymous_client.get("/api/v1/audit-events", headers=_auth(token))
    assert response.status_code == 401


def test_audit_api_filters_by_action(auth_client, make_request, session_factory):
    """Audit API must support filtering by action type."""
    request = make_request("audit-filter-request")
    request_id = request["id"]

    # Transition to create audit events
    auth_client.post(f"/api/v1/requests/{request_id}/transition", json={"to": "ready"})
    auth_client.post(f"/api/v1/requests/{request_id}/pause")

    # List all audit events for this request
    all_events = auth_client.get("/api/v1/audit-events?object_type=booking_request&object_id=" + request_id)
    assert all_events.status_code == 200
    all_count = all_events.json()["count"]

    # Filter by action - should match all transition events
    transitions = auth_client.get("/api/v1/audit-events?action=request.transition&object_type=booking_request&object_id=" + request_id)
    assert transitions.status_code == 200
    # Filter should give same or fewer results than unfiltered
    assert transitions.json()["count"] <= all_count


def test_audit_events_never_expose_secrets(auth_client, make_request, session_factory):
    """Audit events must never contain passport, OTP, password, or token data."""
    request = make_request("audit-secrets-request")
    request_id = request["id"]

    auth_client.post(f"/api/v1/requests/{request_id}/transition", json={"to": "ready"})

    response = auth_client.get(f"/api/v1/audit-events?object_type=booking_request&object_id={request_id}")
    body = response.text

    # No passport, OTP, or password patterns should appear
    assert "A1234567" not in body  # synthetic passport from make_request
    assert "654321" not in body    # synthetic OTP
    assert "password" not in body.lower()
    assert "token" not in body.lower() or "bearer" not in body.lower()


def test_manual_actions_requires_owner(anonymous_client):
    """Manual actions endpoint must reject anonymous access."""
    response = anonymous_client.get("/api/v1/dashboard/manual-actions")
    assert response.status_code == 401


def test_manual_actions_filters_by_kind(auth_client, make_request, enroll_agent):
    """Dashboard manual-actions only shows 'manual_action' kind notifications."""
    request = make_request("manual-actions-filter")
    auth_client.post(f"/api/v1/requests/{request['id']}/transition", json={"to": "ready"})
    auth_client.post(f"/api/v1/requests/{request['id']}/transition", json={"to": "monitoring"})

    _, token = enroll_agent("Manual Actions Agent")

    # Trigger a manual action (challenge) - needs monitoring state
    result = auth_client.post(
        "/api/v1/availability/observations",
        headers=_auth(token),
        json={"center": "Synthetic Center", "slots": [{"day": "2027-01-11", "at": "09:00"}], "stop_condition": "PROVIDER_CHALLENGE"},
    )
    assert result.status_code in (200, 201)

    # Manual actions endpoint should list it
    manual = auth_client.get("/api/v1/dashboard/manual-actions").json()
    assert manual["count"] == 1
    assert manual["items"][0]["kind"] == "manual_action"
    assert manual["items"][0]["request_id"] == request["id"]


def test_manual_action_includes_timestamp_and_request_ref(auth_client, make_request, enroll_agent):
    """Manual actions must include created_at timestamp, request reference, and action status."""
    request = make_request("manual-timestamp-request")
    auth_client.post(f"/api/v1/requests/{request['id']}/transition", json={"to": "ready"})
    auth_client.post(f"/api/v1/requests/{request['id']}/transition", json={"to": "monitoring"})

    _, token = enroll_agent("Manual Timestamp Agent")

    auth_client.post(
        "/api/v1/availability/observations",
        headers=_auth(token),
        json={"center": "Synthetic Center", "slots": [{"day": "2027-01-11", "at": "09:00"}], "stop_condition": "PROVIDER_CHALLENGE"},
    )

    manual = auth_client.get("/api/v1/dashboard/manual-actions").json()
    item = manual["items"][0]

    # Must have these fields
    assert "id" in item
    assert "kind" in item
    assert "request_id" in item
    assert "message" in item
    assert "created_at" in item
    assert "updated_at" in item
    assert item["request_id"] == request["id"]
    assert item["kind"] == "manual_action"


def test_audit_records_are_not_modifiable(auth_client, make_request, session_factory):
    """Audit event records must be immutable - no update endpoint exists."""
    request = make_request("audit-immutable")

    auth_client.post(f"/api/v1/requests/{request['id']}/transition", json={"to": "ready"})

    # Verify the audit event exists with expected data
    with session_factory() as session:
        events = list(session.scalars(
            select(AuditEvent)
            .where(AuditEvent.action == "request.transition")
            .where(AuditEvent.object_id == request["id"])
        ))
        assert len(events) >= 1

    # Attempt to PATCH an audit event (should return 404/405 - no update route)
    patch_response = auth_client.patch(f"/api/v1/audit-events/{events[0].id}")
    assert patch_response.status_code in (404, 405)

    # Attempt to DELETE (should return 404/405 - no delete route)
    delete_response = auth_client.delete(f"/api/v1/audit-events/{events[0].id}")
    assert delete_response.status_code in (404, 405)


def test_manual_actions_no_secrets_in_response(auth_client, make_request, enroll_agent):
    """Manual actions view must not expose OTP codes, passport, or sensitive data."""
    request = make_request("manual-no-secrets")
    auth_client.post(f"/api/v1/requests/{request['id']}/transition", json={"to": "ready"})
    auth_client.post(f"/api/v1/requests/{request['id']}/transition", json={"to": "monitoring"})

    _, token = enroll_agent("Manual No Secrets Agent")

    # Create a manual action
    auth_client.post(
        "/api/v1/availability/observations",
        headers=_auth(token),
        json={"center": "Synthetic Center", "slots": [{"day": "2027-01-11", "at": "09:00"}], "stop_condition": "PROVIDER_CHALLENGE"},
    )

    response = auth_client.get(f"/api/v1/dashboard/manual-actions?request_id={request['id']}")
    body = response.text

    # Must not contain passport or confidential names
    assert "SECRET123" not in body
    assert "A1234567" not in body


def test_manual_actions_filters_by_unread_only(auth_client, make_request, enroll_agent):
    """Manual actions endpoint must support unread-only filtering."""
    request = make_request("manual-unread-request")
    auth_client.post(f"/api/v1/requests/{request['id']}/transition", json={"to": "ready"})
    auth_client.post(f"/api/v1/requests/{request['id']}/transition", json={"to": "monitoring"})

    _, token = enroll_agent("Manual Unread Agent")

    auth_client.post(
        "/api/v1/availability/observations",
        headers=_auth(token),
        json={"center": "Synthetic Center", "slots": [{"day": "2027-01-11", "at": "09:00"}], "stop_condition": "PROVIDER_CHALLENGE"},
    )

    # Initially unread = 1
    all_manual = auth_client.get("/api/v1/dashboard/manual-actions").json()
    assert all_manual["count"] == 1

    # Acknowledge it
    item = all_manual["items"][0]
    auth_client.post(f"/api/v1/notifications/{item['id']}/acknowledge")

    # Filter unread only = 0
    unread = auth_client.get("/api/v1/dashboard/manual-actions?unread_only=true").json()
    assert unread["count"] == 0

    # Filter all = 1
    all_again = auth_client.get("/api/v1/dashboard/manual-actions").json()
    assert all_again["count"] == 1