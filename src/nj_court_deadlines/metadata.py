"""Machine-readable service capabilities and safety policy.

This module is intentionally independent of the calculation engine so every
transport can expose the same contract without duplicating policy text.
"""

from typing import Any

PACKAGE_VERSION = "0.1.0"
PROTOCOL_VERSION = "1"
CALCULATION_POLICY = "fail_closed"


def get_capabilities() -> dict[str, Any]:
    """Return the stable, machine-readable service capability contract."""
    return {
        "service": "nj-court-deadlines",
        "package_version": PACKAGE_VERSION,
        "protocol_version": PROTOCOL_VERSION,
        "calculation_policy": CALCULATION_POLICY,
        "legal_advice": False,
        "supported_deadline_types": [
            "motion_moving",
            "motion_opposition",
            "motion_reply",
            "civil_answer",
            "reconsideration",
            "appeal",
            "time_period",
        ],
        "calculation_status": "unsupported",
        "verified_coverage": [],
        "interfaces": {
            "python": True,
            "cli": True,
            "mcp_stdio": True,
            "rest_local": True,
        },
        "safety_invariants": [
            "A missing or unverified rule edition never produces a due date.",
            "An unverified court calendar never produces a due date.",
            "A caller-supplied order cannot create a missing legal baseline.",
            "Clients must display status and reason before any date.",
        ],
    }
