"""Normalization + grid-structure derivation (BE-005)."""

from __future__ import annotations

from app.game.normalize import (
    build_structure,
    extract_core,
    fold_accents,
    normalize_loose,
    strip_leading_article,
)


def test_reference_great_barrier_reef():
    s = build_structure("The Great Barrier Reef")
    # The reference case: article stripped, core = GREATBARRIERREEF, lens [5,7,4].
    assert s.article == "The"
    assert s.words == ["Great", "Barrier", "Reef"]
    assert s.core == "GREATBARRIERREEF"
    assert s.core_length == 16
    assert s.lens == [5, 7, 4]
    assert s.word_count == 3
    assert s.word_templates == ["_____", "_______", "____"]


def test_articles_a_an_stripped():
    assert build_structure("A Tale of Two Cities").article == "A"
    assert build_structure("An Inspector Calls").article == "An"
    # A one-word phrase that *is* an article is not stripped to nothing.
    assert build_structure("The").article is None


def test_accents_folded_into_core():
    s = build_structure("Café Society")
    assert s.core == "CAFESOCIETY"
    assert fold_accents("naïve résumé") == "naive resume"


def test_punctuation_is_prefilled_not_judged():
    s = build_structure("AC/DC")
    # Slash is a prefilled literal; only the letters are judged.
    assert s.core == "ACDC"
    assert s.lens == [4]
    assert s.word_templates == ["__/__"]


def test_extract_core_ignores_spaces_and_punctuation():
    assert extract_core("great barrier reef") == "GREATBARRIERREEF"
    assert extract_core("GREAT-BARRIER-REEF") == "GREATBARRIERREEF"


def test_normalize_loose_and_article_split():
    assert normalize_loose("  The  Great, Barrier! Reef ") == "the great barrier reef"
    article, rest = strip_leading_article("the great barrier reef")
    assert article == "the"
    assert rest == "great barrier reef"
