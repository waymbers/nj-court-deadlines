"""Application-independent deadline interface."""

from .calendar import get_court_calendar
from .engine import (DeadlineRequest, calculate_deadline, calculate_motion_schedule,
                     check_deadline_applicability, compute_time_period, explain_calculation)
from .sources import get_deadline_evidence, get_rule_source

__all__ = ["DeadlineRequest", "calculate_deadline", "calculate_motion_schedule",
           "check_deadline_applicability", "compute_time_period", "explain_calculation",
           "get_court_calendar", "get_rule_source", "get_deadline_evidence"]
