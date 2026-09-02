"""Auto-generated clue ladder for OTDB-seeded questions (BE-003).

The player already sees category + difficulty on the card, and the word/letter
structure the instant guess 1 is submitted. These tests pin the invariant that
the auto clues add *new* signal at each rung and never leak the full answer
before the final clue.
"""

from __future__ import annotations

import re

import pytest

from app.game.normalize import build_structure
from app.seed.loader import _auto_clues

# A spread of real OTDB-shaped answers: single/multi word, articles, inner
# stop-words, embedded digits, accents.
ANSWERS = [
    "Tokyo",
    "Jupiter",
    "The Beatles",
    "The Great Gatsby",
    "Mount Kilimanjaro",
    "Australia",
    "The Colossus of Rhodes",
    "Apollo 11",
    "Café",
]


def _skeleton(clue3: str) -> str:
    """Pull the masked skeleton out of clue_3's prose wrapper."""
    return clue3.split(": ", 1)[1]


@pytest.mark.parametrize("answer", ANSWERS)
def test_clues_are_deterministic(answer: str) -> None:
    assert _auto_clues(answer) == _auto_clues(answer)


@pytest.mark.parametrize("answer", ANSWERS)
def test_no_clue_restates_category(answer: str) -> None:
    # Category is always on the card; a clue that names it adds nothing.
    for clue in _auto_clues(answer):
        assert "categor" not in clue.lower()


@pytest.mark.parametrize("answer", ANSWERS)
def test_early_clues_do_not_restate_word_or_letter_counts(answer: str) -> None:
    # word_count / lens are revealed after guess 1, so the two clues that unlock
    # first must not merely echo "<n> words, <m> letters".
    s = build_structure(answer)
    clue_1, clue_2, _ = _auto_clues(answer)
    for clue in (clue_1, clue_2):
        assert "word" not in clue.lower()
        assert f"{s.core_length} letter" not in clue.lower()
        assert not re.search(r"\bletters in total\b", clue.lower())


@pytest.mark.parametrize("answer", ANSWERS)
def test_clues_are_distinct(answer: str) -> None:
    clue_1, clue_2, clue_3 = _auto_clues(answer)
    assert clue_1 != clue_2 != clue_3 != clue_1


@pytest.mark.parametrize("answer", ANSWERS)
def test_no_full_answer_leak_before_final_clue(answer: str) -> None:
    s = build_structure(answer)
    clue_1, clue_2, clue_3 = _auto_clues(answer)
    core = s.core
    # clue_1 / clue_2 never contain the whole core string.
    assert core not in "".join(ch for ch in clue_1.upper() if ch.isalpha())
    assert core not in "".join(ch for ch in clue_2.upper() if ch.isalpha())
    # clue_3's skeleton keeps at least one judged letter hidden for any real
    # (>=2 judged letters) answer.
    if s.core_length >= 2:
        assert "_" in _skeleton(clue_3)


@pytest.mark.parametrize("answer", ANSWERS)
def test_ladder_reveals_strictly_more_letters_each_step(answer: str) -> None:
    s = build_structure(answer)
    _, _, clue_3 = _auto_clues(answer)

    # clue_2 pins the first letter; clue_3's skeleton pins at least as many, and
    # strictly more whenever there is room (multi-word or a word of length >= 4).
    revealed_2 = 1  # the single starting letter
    revealed_3 = sum(1 for ch in _skeleton(clue_3) if ch.isalpha())
    assert revealed_3 >= revealed_2
    room_to_grow = s.word_count > 1 or any(length >= 4 for length in s.lens)
    if room_to_grow:
        assert revealed_3 > revealed_2


def test_composition_clue_counts_vowels_and_consonants() -> None:
    clue_1, _, _ = _auto_clues("Tokyo")  # TOKYO -> O,O vowels; T,K,Y consonants
    assert clue_1 == "The answer has 2 vowels and 3 consonants."


def test_composition_clue_uses_singular_grammar() -> None:
    # "Café" -> core CAFE: A,E vowels (2), C,F consonants (2) -> both plural.
    # "Ra" would be 1/1; use an answer that exercises the singular branch.
    clue_1, _, _ = _auto_clues("Ax")  # AX -> 1 vowel, 1 consonant
    assert "1 vowel " in clue_1 and "1 consonant" in clue_1
    assert "vowels" not in clue_1 and "consonants" not in clue_1


def test_era_hint_fires_for_dated_answers() -> None:
    clue_1, _, _ = _auto_clues("July 1969")
    assert clue_1 == "It dates to the 1960s (20th century)."


def test_era_hint_absent_for_plain_nouns() -> None:
    clue_1, _, _ = _auto_clues("Jupiter")
    assert "dates to" not in clue_1


def test_first_letter_clue_matches_core() -> None:
    _, clue_2, _ = _auto_clues("The Great Gatsby")  # article stripped -> GREAT...
    assert clue_2 == "It starts with the letter 'G'."


def test_skeleton_reveals_first_letter_of_every_word() -> None:
    _, _, clue_3 = _auto_clues("The Colossus of Rhodes")
    skeleton = _skeleton(clue_3)
    assert skeleton == "C______S O_ R____S"


def test_accents_folded_in_clues() -> None:
    clue_1, clue_2, clue_3 = _auto_clues("Café")
    # Core is folded to CAFE -> 2 vowels / 2 consonants, starts with C.
    assert clue_1 == "The answer has 2 vowels and 2 consonants."
    assert clue_2 == "It starts with the letter 'C'."
    assert _skeleton(clue_3) == "C__E"
