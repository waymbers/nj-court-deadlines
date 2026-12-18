import pytest

from nj_court_deadlines import (DeadlineRequest, calculate_deadline, calculate_motion_schedule,
                                compute_time_period, get_court_calendar, get_rule_source)


@pytest.mark.parametrize("kind", ["motion_moving", "motion_opposition", "motion_reply",
                                 "civil_answer", "reconsideration", "appeal", "unknown"])
def test_unverified_authorities_never_produce_a_date(kind):
    result = calculate_deadline(DeadlineRequest(kind, "2026-11-27", "Superior Court"))
    assert result["status"] == "unsupported"
    assert result["due_date"] is None
    assert result["reason"]
    assert result["trace"]


@pytest.mark.parametrize("anchor", ["2026-02-30", "20261127", "", "2026-13-01"])
def test_invalid_date_is_not_calculated(anchor):
    result = calculate_deadline(DeadlineRequest("appeal", anchor, "Superior Court"))
    assert "valid ISO date" in result["reason"]


def test_caller_order_cannot_override_missing_baseline():
    order = {"date": "2027-01-01", "authority": "Case order 123"}
    result = calculate_deadline(DeadlineRequest("appeal", "2026-11-27", "Superior Court", order=order))
    assert result["due_date"] is None
    assert result["trace"][-1] == {"step": "consider_case_order", "order": order, "applied": False}


def test_invalid_period_and_service():
    result = compute_time_period("2026-11-27", "Superior Court", 0, "backwards", service_method="carrier pigeon")
    assert "positive integer" in result["reason"]
    assert "before or after" in result["reason"]
    assert "Unsupported service" in result["reason"]


def test_motion_schedule_and_calendar_fail_closed():
    schedule = calculate_motion_schedule("2026-12-04", "Superior Court")
    assert set(schedule) == {"moving", "opposition", "reply"}
    assert all(item["due_date"] is None for item in schedule.values())
    calendar = get_court_calendar("Superior Court", "2026-11-27")
    assert calendar["status"] == "unsupported"
    assert "do not establish" in calendar["reason"]


def test_sources_are_explicitly_unverified():
    source = get_rule_source("1:6-3")
    assert source["url"].startswith("https://www.njcourts.gov/")
    assert source["source_edition"] is None
    assert source["verification_state"].startswith("unverified")
    assert get_rule_source("missing")["status"] == "unsupported"
