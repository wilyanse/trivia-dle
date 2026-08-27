"""Local auth: signup/login/refresh, guest play, and guest->account merge (BE-008)."""

from __future__ import annotations


def test_signup_login_refresh(client):
    signup = client.post(
        "/api/auth/signup",
        json={"email": "Alice@Example.com", "password": "supersecret", "display_name": "Alice"},
    )
    assert signup.status_code == 201
    body = signup.json()
    assert body["user"]["email"] == "alice@example.com"  # normalized lower
    assert body["user"]["is_guest"] is False
    assert body["access_token"] and body["refresh_token"]

    # Duplicate email is rejected.
    dup = client.post("/api/auth/signup", json={"email": "alice@example.com", "password": "another1"})
    assert dup.status_code == 409

    # Login works and wrong password fails.
    ok = client.post("/api/auth/login", json={"email": "alice@example.com", "password": "supersecret"})
    assert ok.status_code == 200
    bad = client.post("/api/auth/login", json={"email": "alice@example.com", "password": "nope"})
    assert bad.status_code == 401

    # Refresh yields a new token pair.
    refreshed = client.post("/api/auth/refresh", json={"refresh_token": body["refresh_token"]})
    assert refreshed.status_code == 200
    assert refreshed.json()["access_token"]


def test_guest_can_play_and_get_stats(client, auth_headers, reef_answer):
    client.post("/api/daily/guess", json={"guess": reef_answer}, headers=auth_headers)
    stats = client.get("/api/stats", headers=auth_headers)
    assert stats.status_code == 200
    assert stats.json()["played"] == 1
    assert stats.json()["wins"] == 1


def test_guest_upgrade_in_place_preserves_history(client, guest, reef_answer):
    headers = {"Authorization": f"Bearer {guest['token']}"}
    client.post("/api/daily/guess", json={"guess": reef_answer}, headers=headers)  # win as guest

    upgrade = client.post(
        "/api/auth/signup",
        json={"email": "bob@example.com", "password": "supersecret"},
        headers=headers,
    )
    assert upgrade.status_code == 201
    upgraded = upgrade.json()
    # Same underlying user id -> plays and stats carry over automatically.
    assert upgraded["user"]["id"] == guest["user"]["id"]
    assert upgraded["user"]["is_guest"] is False

    new_headers = {"Authorization": f"Bearer {upgraded['access_token']}"}
    stats = client.get("/api/stats", headers=new_headers)
    assert stats.json()["played"] == 1
    assert stats.json()["wins"] == 1


def test_merge_guest_history_into_account(client, guest, reef_answer):
    guest_headers = {"Authorization": f"Bearer {guest['token']}"}
    client.post("/api/daily/guess", json={"guess": reef_answer}, headers=guest_headers)  # guest wins

    account = client.post(
        "/api/auth/signup", json={"email": "carol@example.com", "password": "supersecret"}
    ).json()
    acct_headers = {"Authorization": f"Bearer {account['access_token']}"}

    merged = client.post(
        "/api/auth/merge",
        json={"guest_token": guest["token"]},
        headers=acct_headers,
    )
    assert merged.status_code == 200

    stats = client.get("/api/stats", headers=acct_headers).json()
    assert stats["played"] == 1
    assert stats["wins"] == 1


def test_invalid_token_rejected(client):
    resp = client.get("/api/stats", headers={"Authorization": "Bearer garbage.token.here"})
    assert resp.status_code == 401
