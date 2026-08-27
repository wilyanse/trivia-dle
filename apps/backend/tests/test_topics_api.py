"""Topic request + voting API (BE-016): fuzzy-match, poll cap of 5, 1 vote/user/option,
account-only voting."""

from __future__ import annotations


def _account(client, email):
    resp = client.post("/api/auth/signup", json={"email": email, "password": "password123"})
    assert resp.status_code == 201, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _find(poll, name):
    return next((o for o in poll["poll"] if o["name"] == name), None)


def test_topics_public_empty(client):
    body = client.get("/api/topics").json()
    assert body["poll"] == []
    assert body["total_votes"] == 0


def test_anon_cannot_request_or_vote(client):
    assert client.post("/api/topics", json={"text": "Dinosaurs"}).status_code == 401


def test_guest_forbidden_403(client, auth_headers):
    """A valid guest token is rejected with a clear 403 (anti-brigade)."""
    resp = client.post("/api/topics", json={"text": "Dinosaurs"}, headers=auth_headers)
    assert resp.status_code == 403


def test_request_creates_choice_with_vote(client):
    headers = _account(client, "topic1@example.com")
    body = client.post("/api/topics", json={"text": "Space Exploration"}, headers=headers).json()
    opt = _find(body, "Space Exploration")
    assert opt is not None
    assert opt["votes"] == 1
    assert opt["voted"] is True
    assert opt["status"] == "queued"
    assert body["total_votes"] == 1


def test_fuzzy_request_registers_vote_not_new_choice(client):
    a = _account(client, "fa@example.com")
    b = _account(client, "fb@example.com")
    client.post("/api/topics", json={"text": "Space Exploration"}, headers=a)
    # Near-identical text from a different account -> matched -> a vote, not a new choice.
    body = client.post("/api/topics", json={"text": "space exploration!"}, headers=b).json()
    assert len(body["poll"]) == 1
    assert body["poll"][0]["votes"] == 2
    assert body["total_votes"] == 2


def test_repeat_request_by_same_user_is_idempotent(client):
    headers = _account(client, "idem@example.com")
    client.post("/api/topics", json={"text": "Ancient Rome"}, headers=headers)
    body = client.post("/api/topics", json={"text": "Ancient Rome"}, headers=headers).json()
    assert len(body["poll"]) == 1
    assert body["poll"][0]["votes"] == 1  # 1 vote per user per option


def test_poll_capped_at_five(client):
    headers = _account(client, "cap@example.com")
    names = ["Astronomy", "Ancient Rome", "Marine Biology", "Jazz History", "Volcanoes"]
    for name in names:  # five clearly-distinct topics fill the poll
        resp = client.post("/api/topics", json={"text": name}, headers=headers)
        assert resp.status_code == 200, resp.text
    assert len(client.get("/api/topics").json()["poll"]) == 5
    # A sixth distinct topic with no match -> poll full.
    resp = client.post("/api/topics", json={"text": "Renaissance Painting"}, headers=headers)
    assert resp.status_code == 409
    assert len(client.get("/api/topics").json()["poll"]) == 5


def test_vote_toggle(client):
    author = _account(client, "author@example.com")
    voter = _account(client, "voter@example.com")
    body = client.post("/api/topics", json={"text": "Marine Biology"}, headers=author).json()
    option_id = body["poll"][0]["id"]

    # Voter adds a vote.
    b2 = client.post(f"/api/topics/{option_id}/vote", headers=voter).json()
    assert _find(b2, "Marine Biology")["votes"] == 2
    # Adding again is idempotent (1 vote/user/option).
    b3 = client.post(f"/api/topics/{option_id}/vote", headers=voter).json()
    assert _find(b3, "Marine Biology")["votes"] == 2
    # Removing the voter's vote.
    b4 = client.delete(f"/api/topics/{option_id}/vote", headers=voter).json()
    assert _find(b4, "Marine Biology")["votes"] == 1
    assert _find(b4, "Marine Biology")["voted"] is False


def test_voted_flag_reflects_caller(client):
    author = _account(client, "va@example.com")
    other = _account(client, "vb@example.com")
    client.post("/api/topics", json={"text": "Cryptography"}, headers=author)
    # Anon read -> voted false everywhere.
    assert client.get("/api/topics").json()["poll"][0]["voted"] is False
    # Author sees their own vote; the other account does not.
    assert client.get("/api/topics", headers=author).json()["poll"][0]["voted"] is True
    assert client.get("/api/topics", headers=other).json()["poll"][0]["voted"] is False


def test_vote_unknown_option_404(client):
    headers = _account(client, "unknown@example.com")
    assert client.post("/api/topics/999999/vote", headers=headers).status_code == 404
