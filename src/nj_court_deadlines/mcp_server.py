"""Optional local MCP stdio adapter."""

from typing import Any, Optional

from mcp.server.fastmcp import FastMCP

from . import (DeadlineRequest, calculate_deadline as _calculate_deadline,
               calculate_motion_schedule as _calculate_motion_schedule,
               compute_time_period as _compute_time_period,
               get_capabilities as _get_capabilities,
               get_court_calendar as _get_court_calendar,
               get_rule_source as _get_rule_source)

server = FastMCP("nj-court-deadlines")


@server.tool(description="Return the service version, supported names, verified coverage, and fail-closed safety invariants.")
def get_capabilities() -> dict[str, Any]:
    return _get_capabilities()


@server.tool(description="Evaluate a deadline request. This service returns unsupported until the governing rule and calendar are verified.")
def calculate_deadline(deadline_type: str, anchor_date: str, court: str,
                       service_method: str = "unknown", facts: Optional[dict[str, Any]] = None,
                       order: Optional[dict[str, str]] = None, days: Optional[int] = None,
                       direction: Optional[str] = None) -> dict[str, Any]:
    return _calculate_deadline(DeadlineRequest(deadline_type, anchor_date, court, service_method,
                                               facts if facts is not None else {}, order, days, direction))


@server.tool(description="Evaluate moving, opposition, and reply dates as one fail-closed motion schedule.")
def calculate_motion_schedule(anchor_date: str, court: str) -> dict[str, Any]:
    return _calculate_motion_schedule(anchor_date, court)


@server.tool(description="Evaluate a counted time period. No date is returned until rule and calendar coverage is verified.")
def compute_time_period(anchor_date: str, court: str, days: int, direction: str) -> dict[str, Any]:
    return _compute_time_period(anchor_date, court, days, direction)


@server.tool(description="Look up a registered rule or order source and its verification metadata.")
def get_rule_source(identifier: str) -> dict[str, Any]:
    return _get_rule_source(identifier)


@server.tool(description="Look up calendar coverage for a court and date.")
def get_court_calendar(court: str, date: str) -> dict[str, Any]:
    return _get_court_calendar(court, date)


@server.tool(description="Return the validation and authority trace for a deadline request.")
def explain_calculation(deadline_type: str, anchor_date: str, court: str,
                        service_method: str = "unknown", facts: Optional[dict[str, Any]] = None,
                        order: Optional[dict[str, str]] = None, days: Optional[int] = None,
                        direction: Optional[str] = None) -> dict[str, Any]:
    return calculate_deadline(deadline_type, anchor_date, court, service_method, facts, order, days, direction)


@server.tool(description="Check whether a deadline request is applicable without presenting an unsupported result as a confirmed date.")
def check_deadline_applicability(deadline_type: str, anchor_date: str, court: str,
                                 service_method: str = "unknown", facts: Optional[dict[str, Any]] = None,
                                 order: Optional[dict[str, str]] = None, days: Optional[int] = None,
                                 direction: Optional[str] = None) -> dict[str, Any]:
    return calculate_deadline(deadline_type, anchor_date, court, service_method, facts, order, days, direction)


def main() -> None:
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
