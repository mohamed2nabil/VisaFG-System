"""T4.3 — grouping preview, idempotent batch creation, and request independence (US-002/US-003)."""
from __future__ import annotations

from sqlalchemy import func, select

from visafg.backend.models import RequestBatchMember


def test_preview_splits_21_people_into_5_5_5_5_1(auth_client, make_people):
    person_ids = make_people(21)
    response = auth_client.post(
        "/api/v1/request-batches/preview",
        json={"person_ids": person_ids, "group_size": 5},
    )
    assert response.status_code == 200
    body = response.json()
    assert [len(group) for group in body["groups"]] == [5, 5, 5, 5, 1]
    flattened = [person["id"] for group in body["groups"] for person in group]
    assert flattened == person_ids
    assert len(set(flattened)) == 21


def test_create_batch_links_requests_and_membership(auth_client, make_people, session_factory):
    person_ids = make_people(21)
    response = auth_client.post(
        "/api/v1/request-batches",
        json={
            "person_ids": person_ids,
            "group_size": 5,
            "center": "Synthetic Center",
            "label": "Synthetic Family",
            "idempotency_key": "batch-21",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["created"] is True
    requests = body["requests"]
    assert len(requests) == 5
    assert [request["applicant_count"] for request in requests] == [5, 5, 5, 5, 1]
    assert {request["batch_id"] for request in requests} == {body["batch"]["id"]}
    assert all(1 <= request["applicant_count"] <= 5 for request in requests)
    flattened = [
        applicant["person"]["id"] for request in requests for applicant in request["applicants"]
    ]
    assert flattened == person_ids

    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(RequestBatchMember)) == 21


def test_batch_creation_is_idempotent(auth_client, make_people):
    person_ids = make_people(6)
    payload = {
        "person_ids": person_ids,
        "group_size": 3,
        "center": "Synthetic Center",
        "idempotency_key": "batch-idempotent",
    }
    first = auth_client.post("/api/v1/request-batches", json=payload)
    second = auth_client.post("/api/v1/request-batches", json=payload)
    assert first.status_code == 201
    assert second.status_code == 200
    assert second.json()["created"] is False
    assert first.json()["batch"]["id"] == second.json()["batch"]["id"]
    assert len(second.json()["requests"]) == 2
    listed = auth_client.get("/api/v1/requests").json()
    assert listed["count"] == 2


def test_one_person_batch_is_valid(auth_client, make_people):
    person_ids = make_people(1)
    response = auth_client.post(
        "/api/v1/request-batches",
        json={
            "person_ids": person_ids,
            "group_size": 5,
            "center": "Synthetic Center",
            "idempotency_key": "batch-single",
        },
    )
    assert response.status_code == 201
    assert response.json()["requests"][0]["applicant_count"] == 1


def test_group_size_above_five_is_rejected(auth_client, make_people):
    person_ids = make_people(7)
    response = auth_client.post(
        "/api/v1/request-batches/preview",
        json={"person_ids": person_ids, "group_size": 6},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_GROUP_SIZE"


def test_duplicate_selection_is_rejected(auth_client, make_people):
    person_ids = make_people(2)
    response = auth_client.post(
        "/api/v1/request-batches/preview",
        json={"person_ids": [person_ids[0], person_ids[0]], "group_size": 1},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "DUPLICATE_PERSON"


def test_linked_requests_are_independent(auth_client, make_people):
    person_ids = make_people(6)
    body = auth_client.post(
        "/api/v1/request-batches",
        json={
            "person_ids": person_ids,
            "group_size": 3,
            "center": "Synthetic Center",
            "label": "Independent",
            "idempotency_key": "batch-independent",
        },
    ).json()
    first, second = body["requests"][0]["id"], body["requests"][1]["id"]

    assert auth_client.post(
        f"/api/v1/requests/{first}/transition", json={"to": "ready"}
    ).status_code == 200
    assert auth_client.post(f"/api/v1/requests/{first}/pause").status_code == 200
    assert auth_client.patch(
        f"/api/v1/requests/{second}", json={"center": "Another Center"}
    ).status_code == 200

    listed = {r["id"]: r for r in auth_client.get("/api/v1/requests").json()["items"]}
    assert listed[first]["status"] == "paused"
    assert listed[first]["center"] == "Synthetic Center"
    assert listed[second]["status"] == "draft"
    assert listed[second]["center"] == "Another Center"
