"""JSON command-line interface."""

import argparse
import json

from . import DeadlineRequest, calculate_deadline, calculate_motion_schedule, get_court_calendar, get_deadline_evidence, get_rule_source


def main() -> None:
    parser = argparse.ArgumentParser(description="New Jersey court deadline interface (currently fail-closed).")
    commands = parser.add_subparsers(dest="command", required=True)
    deadline = commands.add_parser("calculate", help="Evaluate a deadline request")
    deadline.add_argument("--type", dest="deadline_type", required=True)
    deadline.add_argument("--anchor-date", required=True)
    deadline.add_argument("--court", required=True)
    deadline.add_argument("--service-method", default="unknown")
    deadline.add_argument("--days", type=int)
    deadline.add_argument("--direction", choices=("before", "after"))
    schedule = commands.add_parser("motion-schedule", help="Evaluate a motion schedule")
    schedule.add_argument("--anchor-date", required=True)
    schedule.add_argument("--court", required=True)
    evidence = commands.add_parser("evidence", help="List NJ publication passages pending review")
    evidence.add_argument("topic", nargs="?", default="")
    source = commands.add_parser("source", help="Look up an official source")
    source.add_argument("identifier")
    calendar = commands.add_parser("calendar", help="Look up a court calendar")
    calendar.add_argument("--court", required=True)
    calendar.add_argument("--date", required=True)
    args = vars(parser.parse_args())
    command = args.pop("command")
    if command == "calculate":
        result = calculate_deadline(DeadlineRequest(**args))
    elif command == "motion-schedule":
        result = calculate_motion_schedule(**args)
    elif command == "evidence":
        result = get_deadline_evidence(**args)
    elif command == "source":
        result = get_rule_source(**args)
    else:
        result = get_court_calendar(**args)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
