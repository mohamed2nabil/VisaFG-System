"""T7.4 — one redacted notification per new match, dedupe, and acknowledgement."""
from __future__ import annotations

from visafg.backend.models import Notification


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _monitor(auth_client, request_id: str) -> None:
    auth_client.post(f"/api/v1/requests/{request_id}/transition", json={"to": "ready"})
    auth_client.post(f"/api/v1/requests/{request_id}/transition", json={"to": "monitoring"})


def _observe(auth_client, token: str, **payload):
    return auth_client.post("/api/v1/availability/observations", headers=_auth(token), json=payload)


def test_each_new_match_notifies_once(auth_client, make_request, enroll_agent):
    request = make_request("notify-request")
    _monitor(auth_client, request["id"])
    _, token = enroll_agent("Notify Agent")
    slots = [
        {"day": "2027-01-11", "at": "09:00"},
        {"day": "2027-01-11", "at": "10:30"},
    ]

    _observe(auth_client, token, center="Synthetic Center", slots=slots)
    first = auth_client.get("/api/v1/notifications").json()
    assert first["count"] == 2
    assert {item["kind"] for item in first["items"]} == {"availability_match"}
    assert {item["state"] for item in first["items"]} == {"unread"}
    assert {item["request_id"] for item in first["items"]} == {request["id"]}

    _observe(auth_client, token, center="Synthetic Center", slots=slots)
    second = auth_client.get("/api/v1/notifications").json()
    assert second["count"] == 2


def test_acknowledgement_is_owner_only_and_idempotent(
    auth_client, anonymous_client, make_request, enroll_agent
):
    request = make_request("ack-request")
    _monitor(auth_client, request["id"])
    _, token = enroll_agent("Ack Agent")
    _observe(
        auth_client,
        token,
        center="Synthetic Center",
        slots=[{"day": "2027-01-11", "at": "09:00"}],
    )
    notification = auth_client.get("/api/v1/notifications").json()["items"][0]

    denied = anonymous_client.post(
        f"/api/v1/notifications/{notification['id']}/acknowledge", headers=_auth(token)
    )
    assert denied.status_code == 401

    first = auth_client.post(f"/api/v1/notifications/{notification['id']}/acknowledge")
    assert first.status_code == 200
    assert first.json()["state"] == "acknowledged"
    assert first.json()["acknowledged_at"] is not None

    second = auth_client.post(f"/api/v1/notifications/{notification['id']}/acknowledge")
    assert second.status_code == 200
    assert second.json()["acknowledged_at"] == first.json()["acknowledged_at"]


def test_manual_action_notification_has_no_applicant_data(
    auth_client, make_request, enroll_agent, session_factory
):
    request = make_request("manual-notify-request")
    person = request["applicants"][0]["person"]
    auth_client.patch(
        f"/api/v1/people/{person['id']}",
        json={"passport_number": "A1234567", "full_name": "Synthetic Private Name"},
    )
    _monitor(auth_client, request["id"])
    _, token = enroll_agent("Manual Notify Agent")

    result = _observe(
        auth_client,
        token,
        center="Synthetic Center",
        stop_condition="PROVIDER_CHALLENGE",
        reason="synthetic passport A1234567 code 654321",
    )
    assert result.status_code == 200

    listed = auth_client.get(
        "/api/v1/notifications", params={"kind": "manual_action"}
    )
    assert listed.json()["count"] == 1
    body = listed.text
    assert "A1234567" not in body
    assert "654321" not in body
    assert "Synthetic Private Name" not in body

    with session_factory() as session:
        row = session.query(Notification).one()
        assert row.dedupe_key == f"manual:{request['id']}:PROVIDER_CHALLENGE"


def test_manual_action_notification_deduplicates(auth_client, make_request, enroll_agent):
    request = make_request("manual-dedupe-request")
    _monitor(auth_client, request["id"])
    _, token = enroll_agent("Manual Dedupe Agent")

    for _ in range(2):
        _observe(
            auth_client,
            token,
            center="Synthetic Center",
            stop_condition="RATE_LIMITED",
        )
    listed = auth_client.get(
        "/api/v1/notifications", params={"kind": "manual_action"}
    ).json()
    assert listed["count"] == 1


def test_notification_listing_filters_by_state(
    auth_client, make_request, enroll_agent
):
    request = make_request("filter-request")
    _monitor(auth_client, request["id"])
    _, token = enroll_agent("Filter Agent")
    _observe(
        auth_client,
        token,
        center="Synthetic Center",
        slots=[{"day": "2027-01-12", "at": "08:15"}],
    )
    notification = auth_client.get("/api/v1/notifications").json()["items"][0]
    auth_client.post(f"/api/v1/notifications/{notification['id']}/acknowledge")

    unread = auth_client.get("/api/v1/notifications", params={"state": "unread"}).json()
    acknowledged = auth_client.get(
        "/api/v1/notifications", params={"state": "acknowledged"}
    ).json()
    assert unread["count"] == 0
    assert acknowledged["count"] == 1
