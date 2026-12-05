"""T4.3/T4.4 — request lifecycle, applicant limits, transitions, audit (FR-009–FR-015)."""
from __future__ import annotations


def _applicants(person_ids):
    return [{"person_id": person_id} for person_id in person_ids]


def _create_request(auth_client, person_ids, key="request-1", **overrides):
    payload = {
        "center": "Synthetic Center",
        "idempotency_key": key,
        "applicants": _applicants(person_ids),
    }
    payload.update(overrides)
    return auth_client.post("/api/v1/requests", json=payload)


def test_request_rejects_zero_or_more_than_five_applicants(auth_client, make_people):
    person_ids = make_people(6)
    empty = auth_client.post(
        "/api/v1/requests",
        json={"center": "Synthetic Center", "idempotency_key": "empty", "applicants": []},
    )
    assert empty.status_code == 422
    assert empty.json()["error"]["code"] == "INVALID_APPLICANT_COUNT"

    too_many = _create_request(auth_client, person_ids, key="six")
    assert too_many.status_code == 422
    assert too_many.json()["error"]["code"] == "INVALID_APPLICANT_COUNT"


def test_add_and_remove_applicants_enforce_limits(auth_client, make_people):
    person_ids = make_people(6)
    request = _create_request(auth_client, person_ids[:5]).json()["request"]
    request_id = request["id"]

    sixth = auth_client.post(
        f"/api/v1/requests/{request_id}/applicants", json={"person_id": person_ids[5]}
    )
    assert sixth.status_code == 422
    assert sixth.json()["error"]["code"] == "INVALID_APPLICANT_COUNT"

    duplicate = auth_client.post(
        f"/api/v1/requests/{request_id}/applicants", json={"person_id": person_ids[0]}
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "DUPLICATE_APPLICANT"

    removed = auth_client.delete(f"/api/v1/requests/{request_id}/applicants/{person_ids[4]}")
    assert removed.status_code == 200
    assert removed.json()["applicant_count"] == 4


def test_removing_the_last_applicant_is_rejected(auth_client, make_people):
    person_ids = make_people(1)
    request = _create_request(auth_client, person_ids).json()["request"]
    response = auth_client.delete(
        f"/api/v1/requests/{request['id']}/applicants/{person_ids[0]}"
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_APPLICANT_COUNT"


def test_transition_table_is_enforced(auth_client, make_people):
    person_ids = make_people(1)
    request = _create_request(auth_client, person_ids).json()["request"]
    request_id = request["id"]

    assert auth_client.post(
        f"/api/v1/requests/{request_id}/transition", json={"to": "ready"}
    ).status_code == 200
    assert auth_client.post(f"/api/v1/requests/{request_id}/pause").status_code == 200
    assert auth_client.post(f"/api/v1/requests/{request_id}/resume").status_code == 200
    assert auth_client.post(f"/api/v1/requests/{request_id}/cancel").status_code == 200

    terminal = auth_client.post(
        f"/api/v1/requests/{request_id}/transition", json={"to": "ready"}
    )
    assert terminal.status_code == 409
    assert terminal.json()["error"]["code"] == "INVALID_STATE_TRANSITION"

    draft = _create_request(auth_client, person_ids, key="draft-complete").json()["request"]
    invalid = auth_client.post(
        f"/api/v1/requests/{draft['id']}/transition", json={"to": "completed"}
    )
    assert invalid.status_code == 409


def test_duplicate_as_new_keeps_applicants_and_starts_draft(auth_client, make_people):
    person_ids = make_people(2)
    request = _create_request(auth_client, person_ids).json()["request"]
    copy = auth_client.post(f"/api/v1/requests/{request['id']}/duplicate", json={})
    assert copy.status_code == 201
    body = copy.json()
    assert body["id"] != request["id"]
    assert body["status"] == "draft"
    assert [a["person"]["id"] for a in body["applicants"]] == person_ids


def test_date_preference_requires_a_date(auth_client, make_people):
    person_ids = make_people(1)
    response = _create_request(
        auth_client, person_ids, key="date-missing", date_preference="chosen_date"
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "MISSING_PREFERRED_DATE"


def test_request_creation_is_idempotent(auth_client, make_people):
    person_ids = make_people(2)
    first = _create_request(auth_client, person_ids, key="same-key")
    second = _create_request(auth_client, person_ids, key="same-key")
    assert first.status_code == 201
    assert second.status_code == 200
    assert first.json()["request"]["id"] == second.json()["request"]["id"]
    assert auth_client.get("/api/v1/requests").json()["count"] == 1


def test_audit_trail_is_redacted(auth_client, caplog, log_text):
    person = auth_client.post(
        "/api/v1/people",
        json={"full_name": "Synthetic Audit", "passport_number": "A1234567"},
    ).json()
    request = _create_request(auth_client, [person["id"]], key="audit-request").json()["request"]
    auth_client.post(f"/api/v1/requests/{request['id']}/transition", json={"to": "ready"})

    response = auth_client.get(
        "/api/v1/audit-events",
        params={"object_type": "booking_request", "object_id": request["id"]},
    )
    assert response.status_code == 200
    actions = {event["action"] for event in response.json()["items"]}
    assert "request.create" in actions
    assert "request.transition" in actions
    assert "A1234567" not in response.text
    assert "A1234567" not in log_text(caplog)
