"""Answer normalization + grid-structure derivation.

The Triviadle grid is built over an answer's *core letters*. The leading article
("the"/"a"/"an"), inter-word spaces, digits and punctuation are pre-filled tiles:
they are never typed by the player and never judged. Matching is case-insensitive
and accent-folded.

Worked example — "The Great Barrier Reef":
    article       = "The"
    words         = ["Great", "Barrier", "Reef"]
    word_templates= ["_____", "_______", "____"]   ('_' marks a judged letter slot)
    lens          = [5, 7, 4]
    core          = "GREATBARRIERREEF"             (16 judged letters)
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

# Leading articles that are pre-filled and excluded from the guessable core.
ARTICLES = {"the", "a", "an"}


@dataclass(frozen=True)
class AnswerStructure:
    """Everything needed to build the grid and grade a guess, derived from raw text."""

    raw: str
    article: str | None
    words: list[str]           # non-article display words, original casing
    word_templates: list[str]  # per word: '_' = judged letter slot, else literal (prefilled)
    lens: list[int]            # judged-letter count per word
    core: str                  # concatenated judged letters, uppercase + accent-folded

    @property
    def core_length(self) -> int:
        return len(self.core)

    @property
    def word_count(self) -> int:
        return len(self.words)


def fold_accents(text: str) -> str:
    """Remove combining marks (café -> cafe) while leaving base characters intact."""
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def normalize_loose(text: str) -> str:
    """Loose form for fuzzy comparison: accent-folded, lowercased, alnum tokens only."""
    folded = fold_accents(text).lower()
    folded = re.sub(r"[^a-z0-9]+", " ", folded)
    return re.sub(r"\s+", " ", folded).strip()


def strip_leading_article(text: str) -> tuple[str | None, str]:
    """Split a leading article off the phrase, if one is present (and not the whole phrase)."""
    stripped = text.strip()
    parts = stripped.split()
    if len(parts) > 1 and parts[0].lower() in ARTICLES:
        return parts[0], " ".join(parts[1:])
    return None, stripped


def build_structure(answer: str) -> AnswerStructure:
    """Derive the full grid structure for an answer string."""
    article, rest = strip_leading_article(answer)
    words = rest.split()

    templates: list[str] = []
    lens: list[int] = []
    core_chars: list[str] = []

    for word in words:
        template_chars: list[str] = []
        judged = 0
        for ch in fold_accents(word):
            if ch.isalpha():
                template_chars.append("_")
                core_chars.append(ch.upper())
                judged += 1
            else:
                # digits + punctuation are prefilled literals, never judged
                template_chars.append(ch.upper())
        templates.append("".join(template_chars))
        lens.append(judged)

    return AnswerStructure(
        raw=answer,
        article=article,
        words=words,
        word_templates=templates,
        lens=lens,
        core="".join(core_chars),
    )


def extract_core(guess: str) -> str:
    """Reduce a raw guess (guesses 2-5) to its judged letters: folded, uppercase, alpha-only.

    Spaces / punctuation the client may or may not include are dropped, so the contract
    is robust regardless of whether the client sends "great barrier reef" or the raw
    16-letter string.
    """
    return "".join(ch.upper() for ch in fold_accents(guess) if ch.isalpha())
