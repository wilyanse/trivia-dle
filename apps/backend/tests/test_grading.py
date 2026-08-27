"""Two-pass Wordle grading + word share cells (BE-005/BE-006)."""

from __future__ import annotations

import pytest

from app.game.grading import grade_letters, is_all_correct, word_cells
from app.game.normalize import build_structure

ANSWER = build_structure("The Great Barrier Reef")  # core GREATBARRIERREEF, lens [5,7,4]


def test_exact_match_all_correct():
    states = grade_letters(ANSWER.core, "GREATBARRIERREEF")
    assert states == ["correct"] * 16
    assert is_all_correct(states)
    assert word_cells(states, ANSWER.lens) == ["g", "g", "g"]


def test_length_mismatch_raises():
    with pytest.raises(ValueError):
        grade_letters("ABC", "ABCD")


def test_two_pass_duplicate_handling():
    # answer SPEED, guess ERASE:
    #  pos0 E vs S -> not green; pos1 R vs P; pos2 A vs E; pos3 S vs E; pos4 E vs D
    #  greens: none. remaining answer letters: S,P,E,E,D
    #  E(0): present (consume one E -> one E left)
    #  R(1): absent
    #  A(2): absent
    #  S(3): present (consume S)
    #  E(4): present (consume last E)
    states = grade_letters("SPEED", "ERASE")
    assert states == ["present", "absent", "absent", "present", "present"]


def test_duplicate_guess_letters_not_overcredited():
    # answer ABCDE (each letter once), guess EEEEE -> only the single E can be present.
    states = grade_letters("ABCDE", "EEEEE")
    assert states == ["absent", "absent", "absent", "absent", "correct"]


def test_word_cells_partial_and_absent():
    # First word fully correct, second all wrong, third partially right.
    states = (
        ["correct"] * 5
        + ["absent"] * 7
        + ["present", "absent", "absent", "absent"]
    )
    assert word_cells(states, ANSWER.lens) == ["g", "x", "y"]


def test_reference_near_miss_grid():
    # A plausible wrong guess against GREATBARRIERREEF, same length (16 letters).
    guess = "GREENBARLEYFIELD"
    assert len(guess) == len(ANSWER.core) == 16
    states = grade_letters(ANSWER.core, guess)
    # G,R,E line up in the first three positions; A vs E does not.
    assert states[0:3] == ["correct", "correct", "correct"]
    # pos3 guesses E: two answer E's (pos10, pos14) remain unmatched, so it's present.
    assert states[3] == "present"
    assert all(s in ("correct", "present", "absent") for s in states)
    assert not is_all_correct(states)
