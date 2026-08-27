"""Practice game API (BE-013).

Grading must be identical to the daily (same app/game/* engine and reveal rules), but
sessions are non-daily and their results must NEVER touch the daily streak/stats.

Grid/answer assertions pin the session to the curated "Great Barrier Reef" question
(core GREATBARRIERREEF, lens [5,7,4]) by inserting the practice row directly, since the
live selector picks a random question from the chosen category.
"""

from __future__ import annotations

from sqlalchemy import select

from app import models

CORE = "GREATBARRIERREEF"
WRONG_16 = "XREATBARRIERREEF"  # same length, differs at pos 0 -> never a win


def _reef_question(db):
    q = db.scalar(
        select(models.Question).where(
            models.Question.external_id == "curated-great-barrier-reef"
        )
    )
    assert q is not None
    return q


def _reef_session(db, user_id, token="reef-practice-session"):
    """Insert a fixed reef practice session for a user; return (token, answer, category)."""
    q = _reef_question(db)
    db.add(
        models.PracticePlay(
            session_token=token, user_id=user_id, question_id=q.id, status="in_progress"
        )
    )
    db.commit()
    return token, q.answer_text, q.category.name


def test_start_practice_requires_auth(client):
    assert client.post("/api/practice", json={}).status_code == 401


def test_start_practice_returns_fresh_state(client, auth_headers, db):
    category = _reef_question(db).category.name
    resp = client.post("/api/practice", json={"category": category}, headers=auth_headers)
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["status"] == "in_progress"
    assert body["guess_number"] == 1
    assert body["answer"] is None
    assert body["lens"] is None
    assert body["word_count"] is None
    assert body["clues"] == []
    assert isinstance(body["session_id"], str) and body["session_id"]
    assert body["category"] == category
    # No daily-only fields leak into the practice contract.
    assert "date" not in body and "puzzle_id" not in body and "next_puzzle_utc" not in body


def test_practice_wrong_guess1_reveals_structure_only(client, guest, auth_headers, db):
    sid, _, _ = _reef_session(db, guest["user"]["id"])
    resp = client.post(
        f"/api/practice/{sid}/guess", json={"guess": "definitely not it"}, headers=auth_headers
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["answer"] is None
    assert body["word_count"] == 3
    assert body["lens"] == [5, 7, 4]
    assert body["article"] == "The"
    g1 = body["guesses"][0]
    assert g1["letter_states"] is None and g1["word_cells"] is None


def test_practice_letter_grid_parity_and_clue_unlock(client, guest, auth_headers, db):
    sid, answer, _ = _reef_session(db, guest["user"]["id"])
    client.post(f"/api/practice/{sid}/guess", json={"guess": "wrong one"}, headers=auth_headers)
    r2 = client.post(f"/api/practice/{sid}/guess", json={"guess": WRONG_16}, headers=auth_headers)
    body = r2.json()
    assert body["status"] == "in_progress"
    g2 = body["guesses"][-1]
    assert len(g2["letter_states"]) == 16
    assert g2["letter_states"][0] == "absent"
    assert len(g2["word_cells"]) == 3
    assert len(body["clues"]) == 1  # clue #1 unlocked on guess 3

    win = client.post(
        f"/api/practice/{sid}/guess", json={"guess": "great barrier reef"}, headers=auth_headers
    )
    wbody = win.json()
    assert wbody["status"] == "won"
    assert wbody["answer"] == answer  # revealed only on terminal
    last = wbody["guesses"][-1]
    assert last["letter_states"] == ["correct"] * 16
    assert last["word_cells"] == ["g", "g", "g"]


def test_practice_length_validation(client, guest, auth_headers, db):
    sid, _, _ = _reef_session(db, guest["user"]["id"])
    client.post(f"/api/practice/{sid}/guess", json={"guess": "nope"}, headers=auth_headers)
    resp = client.post(f"/api/practice/{sid}/guess", json={"guess": "SHORT"}, headers=auth_headers)
    assert resp.status_code == 422


def test_practice_win_on_freeform_then_locked(client, guest, auth_headers, db):
    sid, answer, _ = _reef_session(db, guest["user"]["id"])
    resp = client.post(f"/api/practice/{sid}/guess", json={"guess": answer}, headers=auth_headers)
    assert resp.json()["status"] == "won"
    # finished session rejects further guesses
    again = client.post(f"/api/practice/{sid}/guess", json={"guess": answer}, headers=auth_headers)
    assert again.status_code == 409


def test_practice_loss_after_five_reveals_answer(client, guest, auth_headers, db):
    sid, answer, _ = _reef_session(db, guest["user"]["id"])
    client.post(f"/api/practice/{sid}/guess", json={"guess": "zzz wrong"}, headers=auth_headers)
    for _ in range(4):
        resp = client.post(f"/api/practice/{sid}/guess", json={"guess": WRONG_16}, headers=auth_headers)
    body = resp.json()
    assert body["status"] == "lost"
    assert body["guesses_remaining"] == 0
    assert body["answer"] == answer
    assert len(body["clues"]) == 3


def test_practice_resume_and_ownership(client, guest, auth_headers, db):
    sid, _, _ = _reef_session(db, guest["user"]["id"])
    client.post(f"/api/practice/{sid}/guess", json={"guess": "nope"}, headers=auth_headers)

    resumed = client.get(f"/api/practice/{sid}", headers=auth_headers)
    assert resumed.status_code == 200
    assert resumed.json()["lens"] == [5, 7, 4]

    # A different user cannot see this session (404, not 403 — don't leak existence).
    other = client.post("/api/auth/guest").json()
    other_headers = {"Authorization": f"Bearer {other['access_token']}"}
    assert client.get(f"/api/practice/{sid}", headers=other_headers).status_code == 404


def test_practice_never_touches_daily_stats(client, guest, auth_headers, db):
    """Completing practice games updates practice stats, never the daily Stats/streak."""
    sid, answer, _ = _reef_session(db, guest["user"]["id"])
    client.post(f"/api/practice/{sid}/guess", json={"guess": answer}, headers=auth_headers)

    # Daily stats endpoint must show zero games played.
    daily_stats = client.get("/api/stats", headers=auth_headers).json()
    assert daily_stats["played"] == 0
    assert daily_stats["current_streak"] == 0
    assert daily_stats["wins"] == 0

    # But practice stats were recorded.
    user_id = guest["user"]["id"]
    ps = db.scalar(select(models.PracticeStats).where(models.PracticeStats.user_id == user_id))
    assert ps is not None and ps.played == 1 and ps.wins == 1
    assert ps.guess_distribution == {"1": 1}


def test_start_practice_filters_by_category(client, auth_headers, db):
    category = _reef_question(db).category.name
    body = client.post("/api/practice", json={"category": category}, headers=auth_headers).json()
    assert body["category"] == category


def test_allow_repeats_false_never_dead_ends(client, auth_headers, db):
    """With allow_repeats False in a small category, repeated starts fall back to the
    pool rather than erroring; each start is its own session."""
    category = _reef_question(db).category.name
    first = client.post(
        "/api/practice", json={"category": category, "allow_repeats": False}, headers=auth_headers
    )
    second = client.post(
        "/api/practice", json={"category": category, "allow_repeats": False}, headers=auth_headers
    )
    assert first.status_code == 201 and second.status_code == 201
    assert first.json()["session_id"] != second.json()["session_id"]


def test_practice_unknown_category_404(client, auth_headers):
    resp = client.post(
        "/api/practice", json={"category": "no-such-category-xyz"}, headers=auth_headers
    )
    assert resp.status_code == 404
