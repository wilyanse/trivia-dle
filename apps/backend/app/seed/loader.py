"""Seed loader (BE-003): curated set + Open Trivia DB snapshot into `questions`.

Idempotent: rows are keyed by (source, external_id), so re-running is safe. An
optional best-effort live OTDB fetch can top up content when networking is allowed
(SEED settings), but the bundled snapshot guarantees a playable API fully offline.
"""

from __future__ import annotations

import hashlib
import html
import json
import logging
import re
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import SessionLocal
from ..game.normalize import build_structure
from ..models import Category, Question

logger = logging.getLogger("triviadle.seed")

DATA_DIR = Path(__file__).resolve().parent / "data"


def _slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "misc"


def _get_or_create_category(db: Session, name: str) -> Category:
    slug = _slugify(name)
    category = db.scalar(select(Category).where(Category.slug == slug))
    if category is None:
        category = Category(name=name, slug=slug)
        db.add(category)
        db.flush()
    return category


def _structure_fields(answer: str) -> dict:
    s = build_structure(answer)
    return {
        "answer_core": s.core,
        "answer_lens": list(s.lens),
        "answer_article": s.article,
        "word_templates": list(s.word_templates),
    }


def _upsert_question(db: Session, *, source: str, external_id: str, defaults: dict) -> bool:
    """Insert the question if (source, external_id) is new. Returns True if inserted."""
    existing = db.scalar(
        select(Question).where(
            Question.source == source, Question.external_id == external_id
        )
    )
    if existing is not None:
        return False
    db.add(Question(source=source, external_id=external_id, **defaults))
    return True


def _auto_clues(answer: str, category: str) -> tuple[str, str, str]:
    """Escalating clues for content that ships without hand-written ones (OTDB)."""
    s = build_structure(answer)
    initials = " ".join(w[0].upper() for w in s.words if w)
    clue_1 = f"Category: {category}."
    clue_2 = f"{s.word_count} word(s), {s.core_length} letters in total."
    clue_3 = f"The words start with: {initials}."
    return clue_1, clue_2, clue_3


def load_curated(db: Session) -> int:
    path = DATA_DIR / "curated.json"
    payload = json.loads(path.read_text())
    meta = payload.get("_meta", {})
    inserted = 0
    for item in payload["questions"]:
        category = _get_or_create_category(db, item["category"])
        defaults = {
            "category_id": category.id,
            "difficulty": item.get("difficulty"),
            "question_text": item["question"],
            "answer_text": item["answer"],
            "accepted_answers": item.get("accepted_answers", []),
            "clue_1": item.get("clue_1"),
            "clue_2": item.get("clue_2"),
            "clue_3": item.get("clue_3"),
            "attribution": meta.get("attribution"),
            "license": meta.get("license"),
            "active": True,
            **_structure_fields(item["answer"]),
        }
        if _upsert_question(
            db, source="curated", external_id=item["external_id"], defaults=defaults
        ):
            inserted += 1
    return inserted


def _otdb_external_id(question: str, answer: str) -> str:
    digest = hashlib.sha256(f"{question}::{answer}".encode()).hexdigest()
    return f"otdb-{digest[:16]}"


def _import_otdb_results(db: Session, results: list[dict], meta: dict) -> int:
    inserted = 0
    for row in results:
        question_text = html.unescape(row["question"])
        answer = html.unescape(row["correct_answer"]).strip()
        category_name = html.unescape(row.get("category", "General Knowledge"))
        if not build_structure(answer).core:
            # Skip answers with no gradeable letters (e.g. pure "True"/"False" edge cases).
            continue
        category = _get_or_create_category(db, category_name)
        clue_1, clue_2, clue_3 = _auto_clues(answer, category_name)
        defaults = {
            "category_id": category.id,
            "difficulty": row.get("difficulty"),
            "question_text": question_text,
            "answer_text": answer,
            "accepted_answers": [],
            "clue_1": clue_1,
            "clue_2": clue_2,
            "clue_3": clue_3,
            "attribution": meta.get("attribution", "Open Trivia Database (opentdb.com)"),
            "license": meta.get("license", "CC BY-SA 4.0"),
            "active": True,
            **_structure_fields(answer),
        }
        external_id = _otdb_external_id(question_text, answer)
        if _upsert_question(db, source="otdb", external_id=external_id, defaults=defaults):
            inserted += 1
    return inserted


def load_otdb_snapshot(db: Session) -> int:
    path = DATA_DIR / "otdb_snapshot.json"
    payload = json.loads(path.read_text())
    return _import_otdb_results(db, payload.get("results", []), payload.get("_meta", {}))


def fetch_otdb_live(db: Session, amount: int) -> int:
    """Best-effort live fetch from the OpenTDB API. Never fatal; skipped on any error."""
    try:
        import httpx

        resp = httpx.get(
            "https://opentdb.com/api.php",
            params={"amount": amount, "type": "multiple"},
            timeout=10.0,
        )
        resp.raise_for_status()
        data = resp.json()
        if data.get("response_code") != 0:
            return 0
        meta = {"attribution": "Open Trivia Database (opentdb.com)", "license": "CC BY-SA 4.0"}
        return _import_otdb_results(db, data.get("results", []), meta)
    except Exception as exc:  # noqa: BLE001
        logger.warning("otdb_live_fetch_skipped", extra={"error": str(exc)})
        return 0


def seed_all(db: Session | None = None) -> dict[str, int]:
    settings = get_settings()
    own_session = db is None
    db = db or SessionLocal()
    try:
        curated = load_curated(db)
        snapshot = load_otdb_snapshot(db)
        live = 0
        if settings.otdb_fetch:
            live = fetch_otdb_live(db, settings.otdb_fetch_amount)
        db.commit()
        result = {"curated": curated, "otdb_snapshot": snapshot, "otdb_live": live}
        logger.info("seed_complete", extra=result)
        return result
    finally:
        if own_session:
            db.close()


if __name__ == "__main__":
    from ..logging_config import configure_logging

    configure_logging()
    summary = seed_all()
    print(f"Seed summary: {summary}")
