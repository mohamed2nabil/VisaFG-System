"""T7.2 — the loopback mock provider answers health, availability, and refuses confirmation."""
from __future__ import annotations

import threading

import httpx
import pytest

from visafg.mockprovider.server import create_server
from visafg.mockprovider.site import MockSite


@pytest.fixture
def mock_site_server():
    servers = []

    def _start(challenge: bool = False) -> str:
        server = create_server("127.0.0.1", 0, MockSite(challenge=challenge))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        servers.append((server, thread))
        return f"http://127.0.0.1:{server.server_address[1]}"

    yield _start

    for server, thread in servers:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_health_and_availability_are_local(mock_site_server):
    base_url = mock_site_server()
    with httpx.Client(base_url=base_url, timeout=5) as client:
        assert client.get("/health").json() == {"status": "ok"}
        response = client.get("/centers/Synthetic%20Center/availability.json")
        assert response.status_code == 200
        body = response.json()
        assert body["provider"] == "mock"
        assert [slot["at"] for slot in body["slots"]] == ["09:00", "10:30", "08:15"]

        filtered = client.get(
            "/centers/Synthetic%20Center/availability.json", params={"date": "2027-01-12"}
        )
        assert [(slot["day"], slot["at"]) for slot in filtered.json()["slots"]] == [
            ("2027-01-12", "08:15")
        ]


def test_unknown_center_is_not_found(mock_site_server):
    with httpx.Client(base_url=mock_site_server(), timeout=5) as client:
        response = client.get("/centers/Unknown/availability.json")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "UNKNOWN_CENTER"


def test_form_shows_the_final_control_but_never_submits_it(mock_site_server):
    with httpx.Client(base_url=mock_site_server(), timeout=5) as client:
        form = client.get("/centers/Synthetic%20Center/form")
        assert form.status_code == 200
        assert 'id="final-confirm"' in form.text
        assert 'id="passport-number"' in form.text

        submitted = client.post("/centers/Synthetic%20Center/form", data={"full_name": "Synthetic"})
    assert submitted.status_code == 409
    assert submitted.json()["error"]["code"] == "FINAL_ACTION_MANUAL"


def test_challenge_mode_blocks_availability(mock_site_server):
    with httpx.Client(base_url=mock_site_server(challenge=True), timeout=5) as client:
        response = client.get("/centers/Synthetic%20Center/availability.json")
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "PROVIDER_CHALLENGE"
