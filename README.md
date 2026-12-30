# nj-court-deadlines

An application-independent Python interface for New Jersey court deadlines.
**This is an incomplete, fail-closed prototype: it calculates no filing dates.**
The Judiciary website could not be resolved on December 18, 2026, so the
referenced rule texts and court calendar orders could not be verified. No rule
edition, calendar, court, deadline type, or historical period is currently
supported for calculation. Do not rely on this package for a filing deadline.

The registry links to the [Judiciary rules index](https://www.njcourts.gov/attorneys/rules-of-court),
R. 1:3-1, 1:3-3, 1:6-1, 1:6-3, 4:6-1, 4:49-2, 2:4-1 and 2:4-3, the
[2026–27 court-year order](https://www.njcourts.gov/sites/default/files/notices/2025/07/n250725d.pdf),
and the [November 27, 2026 recess notice](https://www.njcourts.gov/notices/order-day-after-thanksgiving-2026-friday-november-27-2026-designated-a-court-recess-day).
Their registry titles and links are leads, not verified legal text or coverage.
Holiday and recess lists are empty because no calendar was verified; they do not
indicate that any court is open.

## Installation

Requires Python 3.10 or later:

```sh
python -m pip install .
python -m pip install '.[mcp,rest]'  # optional interfaces
```

## Contract

Requests specify `deadline_type`, ISO `anchor_date`, `court`, and optionally
`service_method`, case `facts`, an `order` containing `date` and `authority`,
or `days` and `direction` for `time_period`. Recognized names are
`motion_moving`, `motion_opposition`, `motion_reply`, `civil_answer`,
`reconsideration`, `appeal`, and `time_period`; recognition does **not**
mean that a calculation is supported. No case order can override a missing
baseline.

Every deadline result has `status`, `due_date`, `anchor_date`, `court`,
`authorities`, `rule_edition`, `calendar_id`, `assumptions`, ordered
`trace`, `warnings`, and `reason`. Clients should display the status and
reason prominently, along with any date, source links, assumptions, trace, and
warnings. **Never display `needs_review` or `unsupported` as a confirmed filing
deadline.** This version always returns `unsupported` and a null date; it has
no date arithmetic, verified rule applicability, calendar, tolling, exception,
service, or order-precedence implementation. It does not provide legal advice.
The metadata structure allows editions to be recorded in future; it does not
establish historical coverage.

### Python

```python
from nj_court_deadlines import DeadlineRequest, calculate_deadline

result = calculate_deadline(DeadlineRequest("appeal", "2026-12-01", "Superior Court"))
assert result["status"] == "unsupported" and result["due_date"] is None
```

### CLI

```sh
nj-deadlines --help
nj-deadlines calculate --type appeal --anchor-date 2026-12-01 --court 'Superior Court'
nj-deadlines source 1:6-3
```

### MCP

Configure a local stdio client to launch `nj-deadlines-mcp` after installing the
`mcp` extra. The server exposes eight tools:

- `get_capabilities` — returns protocol version, supported names, verified
  coverage, and safety invariants.
- `calculate_deadline`
- `calculate_motion_schedule`
- `compute_time_period`
- `get_rule_source`
- `get_court_calendar`
- `explain_calculation`
- `check_deadline_applicability`

Every calculation tool is fail-closed. A client must treat `status:
unsupported` and a null `due_date` as a non-result, not as a filing date.

### REST

For local development only:

```sh
uvicorn nj_court_deadlines.rest:app --host 127.0.0.1 --port 8000
curl http://127.0.0.1:8000/healthz
curl http://127.0.0.1:8000/v1/capabilities
curl -X POST http://127.0.0.1:8000/v1/deadlines \
  -H 'Content-Type: application/json' \
  -d '{"deadline_type":"appeal","anchor_date":"2026-12-01","court":"Superior Court"}'
```

OpenAPI is at `/openapi.json` and interactive documentation at `/docs`.
Do not expose this service publicly without a separate security design and
authorization.

## Contributing and verification

Before enabling any calculation, inspect the official rule and applicable
calendar orders, record the exact content, retrieval date, fingerprint, court
scope, edition and verified effective interval, and add independent tests
grounded in official examples. Keep legal holidays, recesses, other closures,
and case-specific orders separate. Test boundary crossings and never infer
historical coverage from a current edition. Verify backward counting and mail
service applicability independently, including exceptions and appeal tolling.

Run `python -m pip install '.[mcp,rest,test]'` and `python -m pytest -q`.
The tests exercise the fail-closed contract, not legal correctness. The CI
matrix is configured for Python 3.10–3.13, but its results must be checked on
the actual workflow run.
