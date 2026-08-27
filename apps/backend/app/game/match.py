"""Guess-1 fuzzy / synonym matching.

Guess 1 is free-form with typo + synonym tolerance. A guess wins if, after loose
normalization, it equals the answer (with or without its leading article) or any
curated alias, OR is within a small Levenshtein distance of one of those targets.
"""

from __future__ import annotations

from collections.abc import Iterable

from .normalize import AnswerStructure, normalize_loose


def levenshtein(a: str, b: str) -> int:
    """Iterative Levenshtein edit distance (fine for short answer strings)."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)

    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        current = [i]
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + cost))
        previous = current
    return previous[-1]


def fuzzy_targets(structure: AnswerStructure, aliases: Iterable[str] | None) -> set[str]:
    """The set of loose-normalized strings a guess-1 answer may match against."""
    targets: set[str] = set()
    targets.add(normalize_loose(structure.raw))
    targets.add(normalize_loose(" ".join(structure.words)))  # article-stripped form
    for alias in aliases or []:
        loose = normalize_loose(alias)
        if loose:
            targets.add(loose)
    targets.discard("")
    return targets


def fuzzy_match_guess1(
    guess: str,
    structure: AnswerStructure,
    aliases: Iterable[str] | None = None,
) -> bool:
    """True if a free-form guess-1 is close enough to count as correct."""
    candidate = normalize_loose(guess)
    if not candidate:
        return False

    targets = fuzzy_targets(structure, aliases)
    if candidate in targets:
        return True

    for target in targets:
        # ~1 typo per 6 characters; keeps false positives low on short answers.
        threshold = max(1, len(target) // 6)
        if levenshtein(candidate, target) <= threshold:
            return True
    return False
