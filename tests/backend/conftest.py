"""Phase 4 backend fixtures. All data is synthetic."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import visafg.backend.models  # noqa: F401  (register ORM metadata)
from visafg.backend.api.app import create_app
from visafg.backend.auth import create_owner
from visafg.backend.db import Base, make_engine, make_session_factory
from visafg.common.config import Settings

OWNER_USERNAME = "owner"
OWNER_PASSWORD = "correct-horse-battery-staple"


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(database_url=f"sqlite:///{tmp_path / 'app.db'}", data_key=b"1" * 32)


@pytest.fixture
def engine(settings):
    engine = make_engine(settings.database_url)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def session_factory(engine):
    return make_session_factory(engine)


@pytest.fixture
def app(settings, session_factory):
    return create_app(settings, session_factory)


@pytest.fixture
def client(app):
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def anonymous_client(app):
    """A separate client with no owner session cookie (agent-scope checks)."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def owner(session_factory):
    with session_factory() as session:
        operator = create_owner(session, OWNER_USERNAME, OWNER_PASSWORD)
        session.commit()
        return operator


@pytest.fixture
def auth_client(client, owner):
    response = client.post(
        "/api/v1/auth/login",
        json={"username": OWNER_USERNAME, "password": OWNER_PASSWORD},
    )
    assert response.status_code == 200, response.text
    return client


@pytest.fixture
def make_people(auth_client):
    def _make(count: int, prefix: str = "Person") -> list[str]:
        ids = []
        for index in range(count):
            payload = {
                "full_name": f"{prefix} {index:02d}",
                "relationship": "child" if index < 20 else "relative",
                "nationality": "Synthetic",
            }
            response = auth_client.post("/api/v1/people", json=payload)
            assert response.status_code == 201, response.text
            ids.append(response.json()["id"])
        return ids

    return _make


@pytest.fixture
def make_request(auth_client, make_people):
    def _make(key: str = "task-request", count: int = 1) -> dict:
        person_ids = make_people(count, prefix=f"Request {key}")
        response = auth_client.post(
            "/api/v1/requests",
            json={
                "center": "Synthetic Center",
                "idempotency_key": key,
                "applicants": [{"person_id": person_id} for person_id in person_ids],
            },
        )
        assert response.status_code == 201, response.text
        return response.json()["request"]

    return _make


@pytest.fixture
def enroll_agent(auth_client):
    def _enroll(name: str = "Synthetic Agent") -> tuple[dict, str]:
        code_response = auth_client.post(
            "/api/v1/agents/enrollment-codes", json={"expires_in_seconds": 900}
        )
        assert code_response.status_code == 201, code_response.text
        code = code_response.json()["code"]
        response = auth_client.post(
            "/api/v1/agents/enroll", json={"code": code, "name": name, "capabilities": {"os": "test"}}
        )
        assert response.status_code == 201, response.text
        body = response.json()
        return body["agent"], body["token"]

    return _enroll


@pytest.fixture
def log_text():
    from visafg.common.logging import JsonFormatter

    def _text(caplog) -> str:
        return "\n".join(JsonFormatter().format(record) for record in caplog.records)

    return _text
