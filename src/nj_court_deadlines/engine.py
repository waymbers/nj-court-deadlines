"""Single fail-closed entry point for all deadline interfaces."""

from dataclasses import asdict, dataclass, field
from datetime import date
from typing import Any, Optional

from .sources import get_rule_source


RULES = {
    "motion_moving": ("1:6-1", "1:6-3", "1:3-1"),
    "motion_opposition": ("1:6-1", "1:6-3", "1:3-1"),
    "motion_reply": ("1:6-1", "1:6-3", "1:3-1"),
    "civil_answer": ("4:6-1", "1:3-1", "1:3-3"),
    "reconsideration": ("4:49-2", "1:3-1", "1:3-3"),
    "appeal": ("2:4-1", "2:4-3", "1:3-1"),
    "time_period": ("1:3-1", "1:3-3"),
}
SERVICE_METHODS = {"ordinary_mail", "personal", "electronic", "other", "unknown"}


@dataclass
class DeadlineRequest:
    deadline_type: str
    anchor_date: str
    court: str
    service_method: str = "unknown"
    facts: dict[str, Any] = field(default_factory=dict)
    order: Optional[dict[str, str]] = None
    days: Optional[int] = None
    direction: Optional[str] = None


def _iso(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def calculate_deadline(request: DeadlineRequest) -> dict[str, Any]:
    identifiers = RULES.get(request.deadline_type, ())
    errors = []
    if not _iso(request.anchor_date):
        errors.append("anchor_date must be a valid ISO date (YYYY-MM-DD).")
    if not isinstance(request.court, str) or not request.court.strip():
        errors.append("court is required.")
    if request.deadline_type not in RULES:
        errors.append("Unknown or unsupported deadline type.")
    if request.service_method not in SERVICE_METHODS:
        errors.append("Unsupported service method.")
    if not isinstance(request.facts, dict):
        errors.append("facts must be an object.")
    if request.deadline_type == "time_period":
        if type(request.days) is not int or request.days <= 0:
            errors.append("days must be a positive integer.")
        if request.direction not in ("before", "after"):
            errors.append("direction must be before or after.")
    if request.order is not None:
        if not isinstance(request.order, dict) or not _iso(request.order.get("date")) or not isinstance(request.order.get("authority"), str) or not request.order["authority"].strip():
            errors.append("order requires a valid date and identifying authority.")
    reason = " ".join(errors) if errors else (
        "No verified rule edition or applicable court calendar is available; no legal deadline can be calculated."
    )
    trace = [{"step": "validate_request", "errors": errors},
             {"step": "check_authorities", "result": "unverified"},
             {"step": "check_calendar", "result": "unverified"}]
    warnings = ["Do not treat this result as a confirmed filing deadline."]
    if request.order is not None:
        trace.append({"step": "consider_case_order", "order": request.order, "applied": False})
        warnings.append("Caller-supplied orders are unverified and cannot supply a deadline without a supported baseline.")
    return asdict(DeadlineResult(
        deadline_type=request.deadline_type,
        anchor_date=request.anchor_date,
        court=request.court,
        authorities=[get_rule_source(identifier) for identifier in identifiers],
        trace=trace, warnings=warnings, reason=reason,
    ))


@dataclass
class DeadlineResult:
    deadline_type: str
    anchor_date: str
    court: str
    authorities: list[dict[str, Any]]
    trace: list[dict[str, Any]]
    warnings: list[str]
    reason: str
    status: str = "unsupported"
    due_date: Optional[str] = None
    rule_edition: Optional[str] = None
    calendar_id: Optional[str] = None
    assumptions: list[str] = field(default_factory=list)


def calculate_motion_schedule(anchor_date: str, court: str, **kwargs: Any) -> dict[str, Any]:
    return {name: calculate_deadline(DeadlineRequest(
        deadline_type="motion_" + name, anchor_date=anchor_date, court=court, **kwargs
    )) for name in ("moving", "opposition", "reply")}


def compute_time_period(anchor_date: str, court: str, days: int, direction: str, **kwargs: Any) -> dict[str, Any]:
    return calculate_deadline(DeadlineRequest("time_period", anchor_date, court, days=days, direction=direction, **kwargs))


def check_deadline_applicability(request: DeadlineRequest) -> dict[str, Any]:
    return calculate_deadline(request)


def explain_calculation(request: DeadlineRequest) -> dict[str, Any]:
    return calculate_deadline(request)
