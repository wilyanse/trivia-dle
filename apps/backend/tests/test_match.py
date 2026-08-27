"""Guess-1 fuzzy / synonym matching (BE-005/BE-006)."""

from __future__ import annotations

from app.game.match import fuzzy_match_guess1, levenshtein
from app.game.normalize import build_structure

REEF = build_structure("The Great Barrier Reef")


def test_exact_match():
    assert fuzzy_match_guess1("The Great Barrier Reef", REEF)


def test_article_insensitive_match():
    # Article-stripped form is accepted.
    assert fuzzy_match_guess1("great barrier reef", REEF)


def test_case_and_punctuation_insensitive():
    assert fuzzy_match_guess1("  GREAT-BARRIER, REEF!! ", REEF)


def test_alias_match():
    mona = build_structure("Mona Lisa")
    assert fuzzy_match_guess1("la gioconda", mona, aliases=["La Gioconda"])


def test_small_typo_tolerated():
    # one transposed/edited letter within threshold
    assert fuzzy_match_guess1("great barier reef", REEF)


def test_clearly_wrong_rejected():
    assert not fuzzy_match_guess1("the pacific ocean", REEF)
    assert not fuzzy_match_guess1("", REEF)


def test_levenshtein_basic():
    assert levenshtein("kitten", "sitting") == 3
    assert levenshtein("abc", "abc") == 0
    assert levenshtein("", "abc") == 3
