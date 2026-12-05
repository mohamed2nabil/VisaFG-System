"""T7.3 — normalization, request matching, deduplication, history, and stops (FR-018)."""
from __future__ import annotations

from sqlalchemy import select

from visafg.backend.models import Task


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _monitor(auth_client, request_id: str) -> None:
    assert auth_client.post(
        f"/api/v1/requests/{request_id}/transition", json={"to": "ready"}
    ).status_code == 200
    assert auth_client.post(
        f"/api/v1/requests/{request_id}/transition", json={"to": "monitoring"}
    ).status_code == 200


def _observe(auth_client, token: str, **payload):
    return auth_client.post("/api/v1/availability/observations", headers=_auth(token), json=payload)


def test_matching_observation_is_recorded_once(auth_client, make_request, enroll_agent):
    request = make_request("availability-request")
    _monitor(auth_client, request["id"])
    _, token = enroll_agent("Availability Agent")
    slots = [
        {"day": "2027-01-11", "at": "09:00"},
        {"day": "2027-01-11", "at": "10:30"},
    ]

    first = _observe(auth_client, token, center="Synthetic Center", slots=slots)
    assert first.status_code == 201
    assert first.json()["created"] == 2
    assert first.json()["matched_requests"] == [request["id"]]

    second = _observe(auth_client, token, center="Synthetic Center", slots=slots)
    assert second.status_code == 200
    assert second.json()["created"] == 0

    history = auth_client.get(
        "/api/v1/availability", params={"request_id": request["id"]}
    ).json()
    assert history["count"] == 2
    assert all(item["source"].startswith("agent:") for item in history["items"])
    assert all(item["observed_at"] for item in history["items"])


def test_chosen_date_only_matches_the_preferred_day(auth_client, make_request, enroll_agent):
    request = make_request("chosen-date-request")
    patched = auth_client.patch(
        f"/api/v1/requests/{request['id']}",
        json={"date_preference": "chosen_date", "preferred_date": "2027-01-12"},
    )
    assert patched.status_code == 200
    _monitor(auth_client, request["id"])
    _, token = enroll_agent("Chosen Date Agent")

    result = _observe(
        auth_client,
        token,
        center="Synthetic Center",
        slots=[
            {"day": "2027-01-11", "at": "09:00"},
            {"day": "2027-01-12", "at": "08:15"},
        ],
    )
    assert result.json()["created"] == 1

    history = auth_client.get(
        "/api/v1/availability", params={"request_id": request["id"], "day": "2027-01-12"}
    ).json()
    assert [(item["day"], item["at"]) for item in history["items"]] == [("2027-01-12", "08:15")]


def test_center_and_time_variants_normalize(auth_client, make_request, enroll_agent):
    request = make_request("normalize-request")
    _monitor(auth_client, request["id"])
    _, token = enroll_agent("Normalize Agent")

    first = _observe(
        auth_client,
        token,
        center="  synthetic   CENTER ",
        slots=[{"day": "2027-01-11", "at": "9:00"}],
    )
    assert first.json()["created"] == 1
    assert first.json()["sightings"][0]["at"] == "09:00"

    repeat = _observe(
        auth_client,
        token,
        center="Synthetic Center",
        slots=[{"day": "2027-01-11", "at": "09:00"}],
    )
    assert repeat.json()["created"] == 0

    history = auth_client.get(
        "/api/v1/availability", params={"request_id": request["id"]}
    ).json()
    assert history["count"] == 1


def test_other_centers_do_not_match(auth_client, make_request, enroll_agent):
    request = make_request("other-center-request")
    _monitor(auth_client, request["id"])
    _, token = enroll_agent("Other Center Agent")

    result = _observe(
        auth_client,
        token,
        center="Second Synthetic Center",
        slots=[{"day": "2027-01-11", "at": "11:00"}],
    )
    assert result.status_code == 200
    assert result.json()["created"] == 0
    assert result.json()["matched_requests"] == []
    assert request["id"] not in result.json()["matched_requests"]


def test_provider_stop_moves_matching_requests_to_needs_manual(
    auth_client, make_request, enroll_agent, session_factory
):
    request = make_request("challenge-request")
    _monitor(auth_client, request["id"])
    task = auth_client.post(
        "/api/v1/tasks",
        json={"request_id": request["id"], "idempotency_key": "challenge-task"},
    ).json()["task"]
    _, token = enroll_agent("Challenge Agent")

    result = _observe(
        auth_client,
        token,
        center="Synthetic Center",
        stop_condition="PROVIDER_CHALLENGE",
        reason="synthetic challenge page",
    )
    assert result.status_code == 200
    assert result.json()["stopped_requests"] == [request["id"]]

    updated = auth_client.get(f"/api/v1/requests/{request['id']}").json()
    assert updated["status"] == "needs_manual"
    assert updated["status_reason"].startswith("PROVIDER_CHALLENGE")

    with session_factory() as session:
        row = session.scalar(select(Task).where(Task.id == task["id"]))
        assert row.state == "cancelled"


def test_invalid_slot_is_rejected(auth_client, make_request, enroll_agent):
    request = make_request("invalid-slot-request")
    _monitor(auth_client, request["id"])
    _, token = enroll_agent("Invalid Slot Agent")

    result = _observe(
        auth_client,
        token,
        center="Synthetic Center",
        slots=[{"day": "not-a-date", "at": "09:00"}],
    )
    assert result.status_code == 422
    assert result.json()["error"]["code"] == "INVALID_SLOT"


def test_observation_requires_an_agent_token(auth_client):
    result = auth_client.post(
        "/api/v1/availability/observations",
        json={"center": "Synthetic Center", "slots": [{"day": "2027-01-11", "at": "09:00"}]},
    )
    assert result.status_code == 401
    assert result.json()["error"]["code"] == "AUTH_REQUIRED"
