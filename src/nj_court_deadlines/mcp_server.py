"""Optional local MCP stdio adapter."""

from typing import Any, Optional

from mcp.server.fastmcp import FastMCP

from . import (DeadlineRequest, calculate_deadline as _calculate_deadline,
               calculate_motion_schedule as _calculate_motion_schedule,
               compute_time_period as _compute_time_period,
               get_court_calendar as _get_court_calendar,
               get_deadline_evidence as _get_deadline_evidence,
               get_rule_source as _get_rule_source)

server = FastMCP("nj-court-deadlines")


@server.tool()
def calculate_deadline(deadline_type: str, anchor_date: str, court: str,
                       service_method: str = "unknown", facts: Optional[dict[str, Any]] = None,
                       order: Optional[dict[str, str]] = None, days: Optional[int] = None,
                       direction: Optional[str] = None) -> dict[str, Any]:
    return _calculate_deadline(DeadlineRequest(deadline_type, anchor_date, court, service_method,
                                               facts if facts is not None else {}, order, days, direction))


@server.tool()
def calculate_motion_schedule(anchor_date: str, court: str) -> dict[str, Any]:
    return _calculate_motion_schedule(anchor_date, court)


@server.tool()
def compute_time_period(anchor_date: str, court: str, days: int, direction: str) -> dict[str, Any]:
    return _compute_time_period(anchor_date, court, days, direction)


@server.tool()
def get_deadline_evidence(topic: str = "") -> dict[str, Any]:
    """Show official NJ excerpts pending review. Omit topic for all. Never confirm dates from these excerpts."""
    return _get_deadline_evidence(topic)


@server.tool()
def get_rule_source(identifier: str) -> dict[str, Any]:
    return _get_rule_source(identifier)


@server.tool()
def get_court_calendar(court: str, date: str) -> dict[str, Any]:
    return _get_court_calendar(court, date)


@server.tool()
def explain_calculation(deadline_type: str, anchor_date: str, court: str,
                        service_method: str = "unknown", facts: Optional[dict[str, Any]] = None,
                        order: Optional[dict[str, str]] = None, days: Optional[int] = None,
                        direction: Optional[str] = None) -> dict[str, Any]:
    return calculate_deadline(deadline_type, anchor_date, court, service_method, facts, order, days, direction)


@server.tool()
def check_deadline_applicability(deadline_type: str, anchor_date: str, court: str,
                                 service_method: str = "unknown", facts: Optional[dict[str, Any]] = None,
                                 order: Optional[dict[str, str]] = None, days: Optional[int] = None,
                                 direction: Optional[str] = None) -> dict[str, Any]:
    return calculate_deadline(deadline_type, anchor_date, court, service_method, facts, order, days, direction)


def main() -> None:
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
