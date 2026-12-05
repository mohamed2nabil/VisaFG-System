"""T4.3/T4.4 — owner authentication and session handling (D-021)."""
from __future__ import annotations

from sqlalchemy import select

from visafg.backend.models import OwnerSession
from visafg.common import crypto

OWNER_USERNAME = "owner"
OWNER_PASSWORD = "correct-horse-battery-staple"


def test_business_routes_require_authentication(client):
    response = client.get("/api/v1/people")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_REQUIRED"


def test_health_is_public(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_login_rejects_bad_password(client, owner):
    response = client.post(
        "/api/v1/auth/login", json={"username": OWNER_USERNAME, "password": "wrong-password"}
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_REQUIRED"


def test_login_sets_hardened_cookie(client, owner):
    response = client.post(
        "/api/v1/auth/login", json={"username": OWNER_USERNAME, "password": OWNER_PASSWORD}
    )
    assert response.status_code == 200
    cookie_header = response.headers["set-cookie"]
    assert "HttpOnly" in cookie_header
    assert "SameSite=strict" in cookie_header


def test_session_token_is_stored_only_as_a_hash(client, owner, session_factory):
    response = client.post(
        "/api/v1/auth/login", json={"username": OWNER_USERNAME, "password": OWNER_PASSWORD}
    )
    raw_token = response.cookies["visafg_session"]
    with session_factory() as session:
        row = session.scalar(select(OwnerSession))
        assert row is not None
        assert row.token_hash != raw_token
        assert row.token_hash == crypto.token_hash(raw_token)


def test_logout_revokes_the_session(client, owner):
    client.post("/api/v1/auth/login", json={"username": OWNER_USERNAME, "password": OWNER_PASSWORD})
    assert client.get("/api/v1/auth/me").status_code == 200
    assert client.post("/api/v1/auth/logout").status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 401


def test_me_identifies_owner(auth_client):
    response = auth_client.get("/api/v1/auth/me")
    assert response.status_code == 200
    assert response.json()["operator"]["username"] == OWNER_USERNAME
