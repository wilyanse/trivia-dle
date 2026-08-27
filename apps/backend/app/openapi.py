"""Dump the generated OpenAPI schema to apps/backend/openapi.json.

Run: `python -m app.openapi`  (or `make openapi`). Keeps the published contract in
sync with the code so the frontend can codegen a typed client.
"""

from __future__ import annotations

import json
from pathlib import Path

from .main import app

OUTPUT = Path(__file__).resolve().parent.parent / "openapi.json"


def dump() -> Path:
    schema = app.openapi()
    OUTPUT.write_text(json.dumps(schema, indent=2, sort_keys=False) + "\n")
    return OUTPUT


if __name__ == "__main__":
    path = dump()
    print(f"Wrote OpenAPI schema to {path}")
