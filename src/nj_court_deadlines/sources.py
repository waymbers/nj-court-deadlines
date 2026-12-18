"""Registry of source locations; locations are not verified rule text."""

import json
from importlib.resources import files
from typing import Any


def get_rule_source(identifier: str) -> dict[str, Any]:
    sources = json.loads(files("nj_court_deadlines").joinpath("data/sources.json").read_text(encoding="utf-8"))
    if identifier not in sources:
        return {"identifier": identifier, "status": "unsupported", "reason": "Unknown source identifier."}
    return {
        "identifier": identifier,
        **sources[identifier],
        "court_scope": None,
        "publication_date": None,
        "effective_from": None,
        "effective_through": None,
        "source_edition": None,
        "retrieved_at": None,
        "retrieval_attempted_at": "2026-12-18",
        "verification_state": "unverified: official site unavailable during retrieval attempt",
        "content_fingerprint": None,
    }
