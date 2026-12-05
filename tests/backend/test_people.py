"""T4.2/T4.3 — central people registry has no five-person cap and protects passports."""
from __future__ import annotations

import json

from sqlalchemy import select

from visafg.backend.models import Person


def test_population_is_not_capped_at_five(auth_client, make_people):
    ids = make_people(25)
    response = auth_client.get("/api/v1/people")
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 25
    assert {person["id"] for person in body["items"]} == set(ids)
    assert sum(1 for person in body["items"] if person["relationship"] == "child") == 20


def test_passport_is_masked_in_response_and_encrypted_at_rest(
    auth_client, session_factory, caplog, log_text
):
    response = auth_client.post(
        "/api/v1/people",
        json={"full_name": "Synthetic Passport", "passport_number": "A1234567"},
    )
    assert response.status_code == 201
    body = response.json()
    assert "A1234567" not in response.text
    assert body["passport_masked"] == "••••••67"

    with session_factory() as session:
        person = session.scalar(select(Person).where(Person.id == body["id"]))
        assert person is not None
        assert person.passport_number_enc is not None
        assert "A1234567" not in person.passport_number_enc

    assert "A1234567" not in log_text(caplog)


def test_search_and_archive(auth_client, make_people):
    ids = make_people(3, prefix="Searchable")
    assert auth_client.get("/api/v1/people", params={"search": "Searchable 01"}).json()["count"] == 1

    assert auth_client.post(f"/api/v1/people/{ids[0]}/archive").status_code == 200
    assert auth_client.get("/api/v1/people").json()["count"] == 2
    with_archived = auth_client.get("/api/v1/people", params={"include_archived": True}).json()
    assert with_archived["count"] == 3


def test_patch_updates_fields_and_never_returns_raw_passport(auth_client, make_people):
    person_id = make_people(1)[0]
    response = auth_client.patch(
        f"/api/v1/people/{person_id}",
        json={"relationship": "spouse", "passport_number": "B7654321"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["relationship"] == "spouse"
    assert body["passport_masked"] == "••••••21"
    assert "B7654321" not in response.text


def test_archived_person_cannot_join_a_request(auth_client, make_people):
    ids = make_people(2)
    auth_client.post(f"/api/v1/people/{ids[1]}/archive")
    response = auth_client.post(
        "/api/v1/requests",
        json={
            "center": "Synthetic Center",
            "idempotency_key": "archived-person-request",
            "applicants": [{"person_id": person_id} for person_id in ids],
        },
    )
    assert response.status_code == 422
    assert json.loads(response.text)["error"]["code"] == "PERSON_ARCHIVED"
