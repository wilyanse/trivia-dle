"""End-to-end daily game API (BE-006/BE-007/BE-010).

These use the `reef_answer` fixture, which pins today's puzzle to "The Great Barrier
Reef" (core GREATBARRIERREEF, lens [5,7,4]) so assertions are deterministic.
"""

from __future__ import annotations

CORE = "GREATBARRIERREEF"
WRONG_16 = "XREATBARRIERREEF"  # same length, differs at pos 0 -> never a win


def test_get_daily_anonymous_hides_structure_and_answer(client, reef_answer):
    resp = client.get("/api/daily")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "in_progress"
    assert body["guess_number"] == 1
    assert body["answer"] is None
    assert body["lens"] is None  # not revealed before guess 1
    assert body["word_count"] is None
    assert body["clues"] == []
    assert "next_puzzle_utc" in body


def test_wrong_guess1_reveals_structure_but_not_answer(client, auth_headers, reef_answer):
    resp = client.post(
        "/api/daily/guess", json={"guess": "definitely not it"}, headers=auth_headers
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "in_progress"
    assert body["answer"] is None
    assert body["word_count"] == 3
    assert body["lens"] == [5, 7, 4]
    assert body["article"] == "The"
    assert body["guesses_remaining"] == 4
    g1 = body["guesses"][0]
    assert g1["letter_states"] is None  # guess 1 has no letter feedback
    assert g1["word_cells"] is None
    assert g1["correct"] is False


def test_win_on_freeform_guess1(client, auth_headers, reef_answer):
    resp = client.post("/api/daily/guess", json={"guess": reef_answer}, headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "won"
    assert body["answer"] == reef_answer  # revealed only on terminal
    # Finished game rejects further guesses (idempotent).
    resp2 = client.post("/api/daily/guess", json={"guess": reef_answer}, headers=auth_headers)
    assert resp2.status_code == 409


def test_fuzzy_guess1_accepts_article_stripped_form(client, auth_headers, reef_answer):
    resp = client.post(
        "/api/daily/guess", json={"guess": "great barrier reef"}, headers=auth_headers
    )
    assert resp.json()["status"] == "won"


def test_length_locked_validation_on_guess2(client, auth_headers, reef_answer):
    client.post("/api/daily/guess", json={"guess": "nope nope"}, headers=auth_headers)  # g1
    # Wrong number of letters -> rejected server-side.
    resp = client.post("/api/daily/guess", json={"guess": "SHORT"}, headers=auth_headers)
    assert resp.status_code == 422
    # Correctly-lengthed (wrong) guess is graded.
    resp_ok = client.post("/api/daily/guess", json={"guess": WRONG_16}, headers=auth_headers)
    assert resp_ok.status_code == 200
    body = resp_ok.json()
    assert body["status"] == "in_progress"
    g2 = body["guesses"][-1]
    assert len(g2["letter_states"]) == 16
    assert g2["letter_states"][0] == "absent"  # X
    assert len(g2["word_cells"]) == 3


def test_win_on_letter_grid_and_clue_unlock(client, auth_headers, reef_answer):
    client.post("/api/daily/guess", json={"guess": "wrong one"}, headers=auth_headers)  # g1
    r2 = client.post("/api/daily/guess", json={"guess": WRONG_16}, headers=auth_headers)  # g2
    assert len(r2.json()["clues"]) == 1  # on guess 3 -> clue #1 unlocked
    win = client.post("/api/daily/guess", json={"guess": "great barrier reef"}, headers=auth_headers)
    body = win.json()
    assert body["status"] == "won"
    assert body["answer"] == reef_answer
    last = body["guesses"][-1]
    assert last["letter_states"] == ["correct"] * 16
    assert last["word_cells"] == ["g", "g", "g"]


def test_loss_after_five_guesses_reveals_answer(client, auth_headers, reef_answer):
    client.post("/api/daily/guess", json={"guess": "zzz wrong"}, headers=auth_headers)  # g1
    for _ in range(4):  # g2..g5
        resp = client.post("/api/daily/guess", json={"guess": WRONG_16}, headers=auth_headers)
    body = resp.json()
    assert body["status"] == "lost"
    assert body["guesses_remaining"] == 0
    assert body["answer"] == reef_answer  # revealed on loss
    # All three clues were unlocked by the final guesses.
    assert len(body["clues"]) == 3


def test_guess_requires_auth(client, reef_answer):
    resp = client.post("/api/daily/guess", json={"guess": "anything"})
    assert resp.status_code == 401
