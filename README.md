# nj-court-deadlines

An application-independent Python interface for New Jersey court deadlines.
**This is an incomplete, fail-closed prototype: it calculates no filing dates.**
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
`mcp` extra. For example, call the `calculate_deadline` tool with
`{"deadline_type":"appeal","anchor_date":"2026-12-01","court":"Superior Court"}`.
The other tools are `calculate_motion_schedule`, `compute_time_period`,
`get_rule_source`, `get_court_calendar`, `explain_calculation`, and
`check_deadline_applicability`.

### REST

For local development only:

```sh
uvicorn nj_court_deadlines.rest:app --host 127.0.0.1 --port 8000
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

Run `python scripts/collect.py review` from the checkout with Pandoc and
Poppler's pdftotext installed, or dispatch the **Collect NJ Judiciary documents
for review** workflow. Use a fresh output directory each time. Only direct
HTTPS responses from www.njcourts.gov are accepted. Redirects require manual
link review. A failed batch exits nonzero and retains the report and partial
results in the directory or the judiciary-review artifact.

Compare each original against its text extraction, including tables, notes,
amendments and cross-references. The identifier can appear in navigation.
A pending_review result cannot establish identity, completeness or authority.
Follow official linked orders separately, including any amendments, and check
the actual motion calendar before using a return date. Collection never
changes runtime rules. The packaged retrieval date describes the last
recorded batch in this checkout.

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

### Discover related public documents

Run `python scripts/spider.py review/new-run` with Pandoc and pdftotext.
The manual Judiciary workflow uses this spider. A branch push alone no longer
requests court pages. The spider checks robots.txt, waits at least two seconds
between page requests, rejects redirects, and stops on access challenges,
401, 403, 429 or 503. Starting with the registry, it considers up to 40 URLs
and two levels of relevant static links on www.njcourts.gov. It does not
execute page scripts. Link labels and paths are discovery hints only.

For offline processing run
`python scripts/spider.py review/offline --batch nj-batch.json`.
The bookmark collects only registry entries. Additional linked URLs missing
from the batch are recorded as unavailable without making network requests.
The manifest includes parent URLs, hashes and review status. A zero exit
does not establish complete coverage, legal accuracy or current applicability.
