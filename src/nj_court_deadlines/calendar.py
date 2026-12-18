"""Calendar lookup deliberately fails closed until an order is verified."""

from typing import Any

from .sources import get_rule_source


def get_court_calendar(court: str, date: str) -> dict[str, Any]:
    return {
        "status": "unsupported",
        "court": court,
        "date": date,
        "calendar_id": None,
        "legal_holidays": [],
        "recess_days": [],
        "reason": "No court calendar has been verified; empty lists do not establish that the court is open.",
        "sources": [get_rule_source("court_year_order"), get_rule_source("recess_order")],
    }
