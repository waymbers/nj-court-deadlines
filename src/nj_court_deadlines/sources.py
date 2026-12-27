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
        "retrieval_attempted_at": "2026-12-25",
        "verification_state": "unverified: official site unavailable during retrieval attempt",
        "content_fingerprint": None,
    }


def get_deadline_evidence(topic: str = "") -> dict[str, Any]:
    """Look up published passages by topic, without approving a deadline."""
    data = files("nj_court_deadlines").joinpath("data/passages.json")
    snapshot = json.loads(data.read_text(encoding="utf-8"))
    entries = []
    for row in snapshot.values():
        for passage in row.get("passages", []):
            entries.append({**passage, "url": row["url"], "sha256": row["sha256"],
                            "retrieved_at": row["retrieved_at"]})
    topics = sorted({entry["topic"] for entry in entries})
    selected = [entry for entry in entries if not topic or entry["topic"] == topic]
    notes = {
        "foreclosure_mediation": (
            "The enacted minimum following receipt and program guidance after service "
            "use different language. Check eligibility, counselor certification, orders "
            "and the applicable court rule. This is not a civil answer deadline."
        ),
        "tax_appeal": "ANJ-1 is marked Rev. 10/16. Confirm current law and the relevant tax and determination.",
        "education_appeal": "This footnote concerns one decision. It does not establish the full appeal rule.",
        "labor_board_appeal": "Limited to judicial review of the Labor Board of Review's final decision.",
        "opra_denial": "The quoted provision covers a named requestor and alternative forums.",
        "opra_appeal": "A Council decision is distinct from a custodian's denial of access.",
    }
    return {
        "status": "needs_review" if selected else "unsupported",
        "due_date": None,
        "reason": "Source excerpts only. Currency, scope, exceptions and court calendars remain unverified.",
        "available_topics": topics,
        "notes": {key: notes[key] for key in topics if key in notes and (not topic or topic == key)},
        "passages": selected,
    }
