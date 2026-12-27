# nj-court-deadlines

An application-independent Python interface for New Jersey court deadlines.
**This is an incomplete, fail-closed prototype: it calculates no filing dates.**
[Read the official NJ source findings](SOURCES.md). The December 27 UTC
snapshot contains 10 passages from eight official publications. They are
available for review separately from the deadline calculator.

On December 25, 2026, all 11 Judiciary links returned HTTP 403 or 503.
See the [collection report](evidence/2026-12-25/manifest.json). No rule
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
`reconsideration`, `appeal`, and `time_period`; recognition does **not** mean
that a calculation is supported. No case order can override a missing baseline.

Every deadline result has `status`, `due_date`, `anchor_date`, `court`,
`authorities`, `rule_edition`, `calendar_id`, `assumptions`, ordered `trace`,
`warnings`, and `reason`. Clients should display the status and reason
prominently, along with any date, source links, assumptions, trace, and
warnings. **Never display `needs_review` or `unsupported` as a confirmed filing
deadline.** The calculator always returns `unsupported` and a null date; it has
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
nj-deadlines evidence
nj-deadlines evidence opra_appeal
```

### MCP

Configure a local stdio client to launch `nj-deadlines-mcp` after installing the
`mcp` extra. For example, call the `calculate_deadline` tool with
`{"deadline_type":"appeal","anchor_date":"2026-12-01","court":"Superior Court"}`.
Use `get_deadline_evidence` with an optional `topic` for publication excerpts,
source links, locators, dates of retrieval, hashes and review notes.
The other tools are `calculate_motion_schedule`, `compute_time_period`,
`get_rule_source`, `get_court_calendar`, `explain_calculation`, and
`check_deadline_applicability`.

### REST

For local development only:

```sh
uvicorn nj_court_deadlines.rest:app --host 127.0.0.1 --port 8000
curl http://127.0.0.1:8000/v1/evidence?topic=education_appeal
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

### Collecting official evidence

Use Python 3.10+, Pandoc and Poppler's pdftotext. Run from the checkout
with a fresh output directory for each run.

```sh
python scripts/spider.py review/full
python scripts/spider.py review/state --state-only
```

The full run collects Judiciary pages into `manifest.json`, with original
documents, extracted text, and up to 200 candidate dates or periods per
document. It accepts up to 40 public Judiciary URLs over two link levels,
including the calendar and notice indexes as discovery leads. Candidates
include surrounding text and may contain publication dates or other unrelated
numbers. Always check the original table or paragraph.

Both runs collect supplementary official publications into
`state/passages.json`. The spider inspects links on NJ agency directory
pages before retrieving the selected linked publications. It reads HTML
paragraphs, list items and PDF pages. Missing links, ambiguous passages or
unexpected editions require review. Most NJ government pages have dynamic
markup, so compare extracted passages as well as hashes across runs.
The State Library is used only to confirm the rules index URL.

The spider uses HTTPS, reads robots.txt and spaces downloads by at least
two seconds per origin. It rejects document redirects. The Legislature's
redirect to its specified state robots policy is handled separately.
A 401, 403, 429, 503 or recognized challenge stops that publisher. Other
publishers can still finish. A nonzero exit indicates a partial or failed
run. The manual GitHub workflow retains partial results as an artifact.
The older `scripts/collect.py` only processes the fixed Judiciary registry.

The packaged evidence file is a snapshot. A run never promotes documents
or changes legal coverage. After inspecting source text, identity, edition,
exceptions and changes, maintainers can update the snapshot separately.
Use `get_deadline_evidence()` to see available topics and review notes.
Use `get_rule_source()` for the original unverified registry.

### Browser collection fallback

Open nj-bookmark.html locally (regenerate with `python scripts/browser.py`
after registry changes). Drag the link to the bookmarks bar. On the public,
signed-out www.njcourts.gov rules page, click it once. It requests only
registered same-origin documents, stops on 403 or 429, and saves one local
nj-batch.json. Browser policy or site restrictions may prevent collection.
Do not disable protections. Keep the batch private.

Run `python scripts/browser.py nj-batch.json review` with Pandoc and
pdftotext installed. Missing or rejected documents produce a nonzero exit.
Browser timestamps and content are supplied by the file and cannot prove
provenance. Check each against the official publication before use.

For offline link discovery and candidate extraction run
`python scripts/spider.py review/offline --batch nj-batch.json`.
This mode never contacts the network. The bookmark collects only registry
entries. Links missing from the batch are recorded as unavailable.
