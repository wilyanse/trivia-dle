"""CORS policy hardening.

Auth is bearer-token, so the API must never combine a wildcard origin with
credentialed CORS — an unsafe policy that browsers reject outright. These tests
lock in that the dev-default "*" origin still works cross-origin, but never with
`access-control-allow-credentials: true`.
"""

from __future__ import annotations

ORIGIN = "https://evil.example.com"


def test_simple_request_allows_cross_origin_without_credentials(client):
    """Dev default (`CORS_ORIGINS="*"`) still answers cross-origin requests..."""
    resp = client.get("/health", headers={"Origin": ORIGIN})
    assert resp.status_code == 200
    assert resp.headers["access-control-allow-origin"] == "*"
    # ...but must not advertise credentialed CORS.
    assert resp.headers.get("access-control-allow-credentials") != "true"


def test_preflight_never_serves_wildcard_plus_credentials(client):
    """A preflight against the wildcard origin must not be credentialed."""
    resp = client.options(
        "/api/daily",
        headers={
            "Origin": ORIGIN,
            "Access-Control-Request-Method": "GET",
        },
    )
    assert resp.status_code == 200
    # Wildcard + credentials is the footgun; ensure it can't be emitted.
    allow_origin = resp.headers.get("access-control-allow-origin")
    allow_creds = resp.headers.get("access-control-allow-credentials")
    assert not (allow_origin == "*" and allow_creds == "true")
    assert allow_creds != "true"
