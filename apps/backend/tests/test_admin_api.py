"""Admin question-authoring API (BE-018): POST /api/admin/questions [+ /bulk].

Covers the auth gate (disabled by default, key required when enabled), the
server-derived grid structure, clue handling, validation, dedupe, and the
partial-success bulk path.
"""

from __future__ import annotations

import pytest
from sqlalchemy import delete, select

from app import models
from app.config import get_settings
from app.db import SessionLocal

ADMIN_KEY = "test-admin-key"


@pytest.fixture(autouse=True)
def _clean_admin_questions():
    """The shared conftest cleanup keeps the seeded catalog, so admin-inserted rows
    would otherwise leak across tests and collide on the content-derived id."""
    yield
    with SessionLocal() as db:
        db.execute(delete(models.Question).where(models.Question.source == "admin"))
        db.commit()


@pytest.fixture
def admin_key(monkeypatch):
    """Enable the admin API with a known key for the duration of a test."""
    monkeypatch.setattr(get_settings(), "admin_api_key", ADMIN_KEY)
    return ADMIN_KEY


@pytest.fixture
def admin_headers(admin_key):
    return {"X-Admin-Key": admin_key}


def _payload(**overrides):
    body = {
        "category": "Science",
        "question": "What force pulls objects toward the Earth's centre?",
        "answer": "Gravity",
        "difficulty": "easy",
    }
    body.update(overrides)
    return body


# ---------------------------------------------------------------------- auth gate
def test_disabled_by_default(client):
    # No ADMIN_API_KEY configured (conftest leaves it unset) -> 503.
    resp = client.post("/api/admin/questions", json=_payload())
    assert resp.status_code == 503, resp.text


def test_requires_key_when_enabled(client, admin_key):
    assert client.post("/api/admin/questions", json=_payload()).status_code == 401


def test_rejects_wrong_key(client, admin_key):
    resp = client.post(
        "/api/admin/questions", json=_payload(), headers={"X-Admin-Key": "nope"}
    )
    assert resp.status_code == 401


# ------------------------------------------------------------------- create happy
def test_create_derives_structure_and_persists(client, admin_headers, db):
    resp = client.post("/api/admin/questions", json=_payload(), headers=admin_headers)
    assert resp.status_code == 201, resp.text
    body = resp.json()

    assert body["source"] == "admin"
    assert body["category"] == "Science"
    assert body["answer"] == "Gravity"
    # Server-derived grid structure (GRAVITY -> one 7-letter word).
    assert body["word_count"] == 1
    assert body["lens"] == [7]
    assert body["active"] is True
    # external_id auto-derived from content.
    assert body["external_id"].startswith("admin-")

    # Actually written to the catalog, and gradeable/selectable.
    row = db.scalar(
        select(models.Question).where(models.Question.id == body["id"])
    )
    assert row is not None
    assert row.source == "admin"
    assert row.answer_core == "GRAVITY"
    assert row.active is True


def test_missing_clues_are_auto_filled(client, admin_headers):
    body = client.post(
        "/api/admin/questions", json=_payload(), headers=admin_headers
    ).json()
    # No clues supplied -> all three come from the deterministic auto ladder.
    assert body["clue_1"] and body["clue_2"] and body["clue_3"]
    assert body["clue_2"] == "It starts with the letter 'G'."


def test_supplied_clues_are_respected(client, admin_headers):
    body = client.post(
        "/api/admin/questions",
        json=_payload(clue_1="It keeps your feet on the ground."),
        headers=admin_headers,
    ).json()
    assert body["clue_1"] == "It keeps your feet on the ground."
    # Unsupplied clues still auto-fill.
    assert body["clue_2"] == "It starts with the letter 'G'."


def test_accepted_answers_round_trip(client, admin_headers):
    body = client.post(
        "/api/admin/questions",
        json=_payload(answer="Mount Everest", accepted_answers=["Everest"]),
        headers=admin_headers,
    ).json()
    assert body["accepted_answers"] == ["Everest"]
    assert body["word_count"] == 2  # MOUNT EVEREST


# --------------------------------------------------------------- validation/dedupe
def test_ungradeable_answer_rejected(client, admin_headers):
    resp = client.post(
        "/api/admin/questions",
        json=_payload(answer="1969"),  # no gradeable letters
        headers=admin_headers,
    )
    assert resp.status_code == 422, resp.text
    assert "gradeable" in resp.json()["detail"].lower()


def test_duplicate_external_id_conflicts(client, admin_headers):
    p = _payload(external_id="admin-custom-1")
    assert client.post("/api/admin/questions", json=p, headers=admin_headers).status_code == 201
    dup = client.post("/api/admin/questions", json=p, headers=admin_headers)
    assert dup.status_code == 409, dup.text


def test_same_content_dedupes_via_derived_id(client, admin_headers):
    # No external_id given: the content-derived id makes a re-post a 409, not a copy.
    assert client.post("/api/admin/questions", json=_payload(), headers=admin_headers).status_code == 201
    assert client.post("/api/admin/questions", json=_payload(), headers=admin_headers).status_code == 409


# ------------------------------------------------------------------------- bulk
def test_bulk_partial_success(client, admin_headers, db):
    resp = client.post(
        "/api/admin/questions/bulk",
        json={
            "questions": [
                _payload(answer="Oxygen", question="Which gas do we breathe to live?"),
                _payload(answer="404", question="A bad one."),  # ungradeable -> error
                _payload(answer="Helium", question="Which gas makes balloons float?"),
            ]
        },
        headers=admin_headers,
    )
    assert resp.status_code == 207, resp.text
    body = resp.json()
    assert len(body["created"]) == 2
    assert {q["answer"] for q in body["created"]} == {"Oxygen", "Helium"}
    assert len(body["errors"]) == 1
    assert body["errors"][0].startswith("1:")  # the second item (index 1) failed

    # The good rows really landed despite the bad sibling.
    count = db.scalar(
        select(models.Question).where(models.Question.answer_text == "Oxygen")
    )
    assert count is not None
