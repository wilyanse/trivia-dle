"""Profile & preferences API (BE-015): /api/me round-trip and /api/categories."""

from __future__ import annotations


def _account(client, email):
    resp = client.post("/api/auth/signup", json={"email": email, "password": "password123"})
    assert resp.status_code == 201, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_me_requires_auth(client):
    assert client.get("/api/me").status_code == 401


def test_me_defaults_for_guest(client, auth_headers):
    body = client.get("/api/me", headers=auth_headers).json()
    assert body["is_guest"] is True
    assert body["allow_repeats"] is False
    assert body["categories"] == []
    assert body["email"] is None


def test_patch_me_round_trip(client):
    headers = _account(client, "prefs@example.com")
    resp = client.patch(
        "/api/me",
        json={"display_name": "Quiz Whiz", "allow_repeats": True, "categories": ["Geography"]},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["display_name"] == "Quiz Whiz"
    assert body["allow_repeats"] is True
    assert body["categories"] == ["Geography"]

    # Persisted across a fresh read.
    again = client.get("/api/me", headers=headers).json()
    assert again["allow_repeats"] is True
    assert again["categories"] == ["Geography"]


def test_patch_me_partial_and_unknown_categories(client):
    headers = _account(client, "partial@example.com")
    client.patch("/api/me", json={"categories": ["Geography"]}, headers=headers)
    # Partial update: allow_repeats only — categories must be untouched.
    body = client.patch("/api/me", json={"allow_repeats": True}, headers=headers).json()
    assert body["categories"] == ["Geography"]
    # Unknown category names are dropped silently (stale FE list can't 500 the call).
    body2 = client.patch(
        "/api/me", json={"categories": ["Geography", "Nonexistent Topic"]}, headers=headers
    ).json()
    assert body2["categories"] == ["Geography"]
    # Clearing the opt-in set.
    body3 = client.patch("/api/me", json={"categories": []}, headers=headers).json()
    assert body3["categories"] == []


def test_categories_public_with_counts(client):
    resp = client.get("/api/categories")
    assert resp.status_code == 200
    cats = resp.json()
    assert cats, "expected seeded categories"
    by_name = {c["name"]: c["count"] for c in cats}
    assert "Geography" in by_name
    assert by_name["Geography"] >= 1
    assert all(isinstance(c["count"], int) for c in cats)


def test_practice_uses_stored_allow_repeats_pref(client, db):
    """When the request omits allow_repeats, the caller's stored preference is used."""
    from sqlalchemy import select

    from app import models

    headers = _account(client, "storedpref@example.com")
    client.patch("/api/me", json={"allow_repeats": True}, headers=headers)
    q = db.scalar(
        select(models.Question).where(
            models.Question.external_id == "curated-great-barrier-reef"
        )
    )
    category = q.category.name
    # Start twice with no allow_repeats in the body; the True pref keeps this from
    # excluding-then-erroring even in a small category.
    for _ in range(2):
        resp = client.post("/api/practice", json={"category": category}, headers=headers)
        assert resp.status_code == 201
