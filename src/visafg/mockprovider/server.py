"""Loopback-only HTTP mock provider (no real provider contact)."""
from __future__ import annotations

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, unquote, urlsplit

from visafg.mockprovider.site import MockSite


def create_server(host: str = "127.0.0.1", port: int = 8765, site: MockSite | None = None):
    site = site or MockSite()

    class Handler(BaseHTTPRequestHandler):
        server_version = "VisaFGMock/0.1"

        def do_GET(self) -> None:  # noqa: N802 (stdlib naming)
            url = urlsplit(self.path)
            parts = [unquote(part) for part in url.path.strip("/").split("/") if part]
            if url.path == "/health":
                self._json({"status": "ok"})
                return
            if not parts:
                self._html(_index(site))
                return
            if parts[0] != "centers" or len(parts) < 2:
                self._not_found()
                return
            center = parts[1]
            if not site.is_known(center):
                self._not_found("UNKNOWN_CENTER")
                return
            if site.is_challenged(center):
                self._challenge()
                return
            if len(parts) == 3 and parts[2] == "availability.json":
                day = parse_qs(url.query).get("date", [None])[0]
                slots = [
                    {"day": slot.day, "at": slot.at, "kind": slot.kind}
                    for slot in site.availability(center, day)
                ]
                self._json({"provider": site.provider, "center": center, "slots": slots})
                return
            if len(parts) == 3 and parts[2] == "form":
                self._html(_form(site, center))
                return
            self._html(_availability_page(site, center))

        def do_POST(self) -> None:  # noqa: N802 (stdlib naming)
            url = urlsplit(self.path)
            if url.path.endswith("/form"):
                # The final control is intentionally inert: completion is manual (D-010).
                self._json(
                    {"error": {"code": "FINAL_ACTION_MANUAL", "message": "Finish manually."}},
                    HTTPStatus.CONFLICT,
                )
                return
            self._not_found()

        def log_message(self, format: str, *args) -> None:  # noqa: A002 (stdlib signature)
            return  # No request logging: paths and query strings are not needed in tests.

        def _json(self, payload: dict, status: HTTPStatus = HTTPStatus.OK) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _html(self, markup: str, status: HTTPStatus = HTTPStatus.OK) -> None:
            body = markup.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _challenge(self) -> None:
            self._json(
                {"error": {"code": "PROVIDER_CHALLENGE", "message": "Manual action required."}},
                HTTPStatus.FORBIDDEN,
            )

        def _not_found(self, message: str = "NOT_FOUND") -> None:
            self._json({"error": {"code": message}}, HTTPStatus.NOT_FOUND)

    return ThreadingHTTPServer((host, port), Handler)


def serve(host: str = "127.0.0.1", port: int = 8765, site: MockSite | None = None) -> None:
    server = create_server(host, port, site)
    print(f"VisaFG mock provider on http://{host}:{server.server_address[1]}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def _index(site: MockSite) -> str:
    links = "".join(
        f'<li><a href="/centers/{quote(center, safe="")}">{center}</a></li>'
        for center in site.centers
    )
    return (
        "<!doctype html><meta charset=utf-8><title>Mock provider</title>"
        f"<h1>Mock provider</h1><ul>{links}</ul>"
    )


def _availability_page(site: MockSite, center: str) -> str:
    rows = "".join(
        f"<li>{slot.day} {slot.at}</li>" for slot in site.availability(center)
    ) or "<li>No slots</li>"
    return (
        f"<!doctype html><meta charset=utf-8><title>{center}</title>"
        f"<h1>{center}</h1><ul>{rows}</ul>"
        f'<p><a href="/centers/{quote(center, safe="")}/form">Open form</a></p>'
    )


def _form(site: MockSite, center: str) -> str:
    controls = "".join(
        f'<label for="{selector[1:]}">{name}</label>'
        f'<input id="{selector[1:]}" name="{name}" />'
        for name, selector in site.fields.items()
    )
    return (
        f"<!doctype html><meta charset=utf-8><title>{center} form</title>"
        f"<h1>{center}</h1><form method=post>{controls}"
        f'<button id="{site.final_control[1:]}" type="submit">Confirm appointment</button>'
        "</form>"
    )
