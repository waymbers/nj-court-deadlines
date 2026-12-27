"""Stage NJ Judiciary documents for manual comparison. Never activate rules."""
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener

REGISTRY = Path(__file__).resolve().parents[1] / "src/nj_court_deadlines/data/sources.json"
LIMIT = 20_000_000


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def download(url, *, host="www.njcourts.gov"):
    if host not in {"www.njcourts.gov", "www.nj.gov", "www.njstatelib.org", "pub.njleg.gov",
                    "njleg.state.nj.us"}:
        raise ValueError("Unapproved publication host")
    if host == "njleg.state.nj.us" and url != "https://njleg.state.nj.us/robots.txt":
        raise ValueError("Only the Legislature's robots policy is permitted here")
    parts = urlsplit(url)
    if (parts.scheme, parts.netloc) != ("https", host):
        raise ValueError("Outside selected NJ origin")
    with build_opener(NoRedirect).open(url, timeout=30) as response:
        if response.status != 200:
            raise ValueError(f"HTTP {response.status}")
        data = response.read(LIMIT + 1)
        if len(data) > LIMIT:
            raise ValueError("Document exceeds size limit")
        return data, response.headers.get_content_type()


def extract(key, data, mime):
    pdf = key == "court_year_order" or (key is None and mime == "application/pdf")
    if pdf:
        if mime != "application/pdf" or not data.startswith(b"%PDF-"):
            raise ValueError("Expected PDF document")
        command = ["pdftotext", "-layout", "-", "-"]
    else:
        if mime != "text/html" or re.search(
            rb"request unsuccessful|incapsula incident|access denied|<title>[^<]*crowdsec challenge|verify you are human", data, re.I
        ):
            raise ValueError("Missing HTML or access challenge")
        command = ["pandoc", "--from=html", "--to=plain", "--wrap=none"]
    body = subprocess.run(command, input=data, capture_output=True,
                          check=True, timeout=30).stdout.decode("utf-8")
    markers = {"rules_index": ["rules of court"], "court_year_order": ["2026", "2027"],
               "recess_order": ["november 27, 2026", "recess"]}
    normalized = " ".join(body.lower().split())
    if len(normalized) < 200 or any(
        marker not in normalized for marker in markers.get(key, [key] if key else [])
    ):
        raise ValueError("Insufficient text or missing document identifier")
    return body


def collect(directory, browser=None):
    directory.mkdir(parents=True, exist_ok=False)
    report = {}
    for key, source in json.loads(REGISTRY.read_text()).items():
        url = source["url"]
        record = report[key] = dict(url=url, status="failed",
                                    attempted_at=datetime.now(timezone.utc).isoformat())
        try:
            if browser:
                record["origin"] = "unverified browser import"
                record["imported_at"] = record.pop("attempted_at")
                data, mime, timestamp = browser(url)
            else:
                data, mime = download(url)
                timestamp = datetime.now(timezone.utc).isoformat()
            body = extract(key, data, mime)
            stem = key.replace(":", "_")
            raw = directory / (stem + (".pdf" if key == "court_year_order" else ".html"))
            raw.write_bytes(data)
            raw.with_suffix(".txt").write_text(body, encoding="utf-8")
            record.update(status="pending_review", file=raw.name,
                          sha256=hashlib.sha256(data).hexdigest(),
                          retrieved_at=timestamp)
        except HTTPError as error:
            record["error"] = f"HTTP {error.code}"
        except (ValueError, OSError, subprocess.SubprocessError) as error:
            record["error"] = str(error)
        if not browser and record.get("error") in {"HTTP 401", "HTTP 403", "HTTP 429", "HTTP 503", "Missing HTML or access challenge"}:
            (directory / "manifest.json").write_text(json.dumps(report, indent=2) + "\n")
            print(key, record["error"], "Stopping collection")
            return 1
        print(key, record.get("error", record["status"]), flush=True)
        (directory / "manifest.json").write_text(json.dumps(report, indent=2) + "\n")
    return int(any(row["status"] == "failed" for row in report.values()))


if __name__ == "__main__":
    sys.exit(collect(Path(sys.argv[1])))
