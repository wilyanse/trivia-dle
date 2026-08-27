"""Two-pass Wordle grading + word-level share cells.

LetterState mirrors the frontend contract: "correct" | "present" | "absent".
WordCell mirrors the frontend share row:      "g" | "y" | "x".
"""

from __future__ import annotations

from typing import Literal

LetterState = Literal["correct", "present", "absent"]
WordCell = Literal["g", "y", "x"]


def grade_letters(answer_core: str, guess_core: str) -> list[LetterState]:
    """Classic two-pass Wordle grade over equal-length core strings.

    Pass 1 marks exact-position hits ("correct") and tallies the remaining answer
    letters. Pass 2 assigns "present" only while an unmatched copy of that letter is
    still available, so duplicate letters are handled exactly like Wordle.
    """
    if len(answer_core) != len(guess_core):
        raise ValueError(
            f"core length mismatch: answer={len(answer_core)} guess={len(guess_core)}"
        )

    n = len(answer_core)
    states: list[LetterState] = ["absent"] * n
    remaining: dict[str, int] = {}

    # Pass 1: greens, and count the leftover answer letters.
    for i in range(n):
        if guess_core[i] == answer_core[i]:
            states[i] = "correct"
        else:
            remaining[answer_core[i]] = remaining.get(answer_core[i], 0) + 1

    # Pass 2: yellows, consuming from the leftover pool left-to-right.
    for i in range(n):
        if states[i] == "correct":
            continue
        ch = guess_core[i]
        if remaining.get(ch, 0) > 0:
            states[i] = "present"
            remaining[ch] -= 1

    return states


def word_cells(states: list[LetterState], lens: list[int]) -> list[WordCell]:
    """Collapse per-letter states into one share cell per word.

    A word is "g" when every judged letter is correct, "y" when it has at least one
    correct/present letter, otherwise "x". This keeps the share grid spoiler-free
    (it never reveals letters, only per-word progress).
    """
    cells: list[WordCell] = []
    idx = 0
    for length in lens:
        segment = states[idx : idx + length]
        idx += length
        if length > 0 and all(s == "correct" for s in segment):
            cells.append("g")
        elif any(s in ("correct", "present") for s in segment):
            cells.append("y")
        else:
            cells.append("x")
    return cells


def is_all_correct(states: list[LetterState]) -> bool:
    return len(states) > 0 and all(s == "correct" for s in states)
