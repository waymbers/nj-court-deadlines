"""Bounded discovery of NJ court deadlines and related NJ state publications."""
import argparse
import hashlib
import json
import re
import subprocess
from html.parser import HTMLParser
from itertools import islice
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlsplit

if __package__:
    from . import browser, collect, official
else:
    import browser
    import collect
    import official

HOST = official.COURTS
# Discovery leads only. They are not legal authority or verified calendar sources.
INDEXES = ("https://www.njcourts.gov/attorneys/calendars", "https://www.njcourts.gov/notices")
TOPIC = re.compile(r"rules?.of.court|court.year|recess|holiday|motion.(?:calendar|days?|schedule)|court.clos|emergenc.{1,12}order|"
                   r"amendment|time.computation|\b(?:1:3|1:6|2:4|4:6|4:49)-\d+\b", re.I)


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.follow = True
        self.href = None
        self.items = []

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if tag == "meta" and a.get("name", "").lower() == "robots":
            if re.search(r"\b(nofollow|none)\b", a.get("content", ""), re.I):
                self.follow = False
        if tag == "a":
            self.href = None if "nofollow" in a.get("rel", "").lower() else a.get("href")
            self.label = a.get("title", "")

    def handle_data(self, data):
        if self.href:
            self.label += data

    def handle_endtag(self, tag):
        if tag == "a" and self.href:
            self.items.append((self.href, self.label))
            self.href = None


def discover(url, data):
    parser = Links()
    parser.feed(data.decode("utf-8", "replace"))
    parser.close()
    if not parser.follow:
        return
    for href, label in parser.items:
        target = urldefrag(urljoin(url, href)).url
        parts = urlsplit(target)
        if (parts.scheme, parts.netloc) != ("https", HOST):
            continue
        if not parts.path.startswith(("/attorneys/", "/notices/", "/sites/default/files/",
                                      "/njcourts_rules_of_court/", "/courts/", "/self-help/")):
            continue
        if TOPIC.search(label + " " + target) or (
                parts.path.lower().endswith(".pdf") and "/notices/" in url):
            yield target


def public_reader():
    return official.reader(HOST)


# Candidate extraction, not legal interpretation. Keep negative and conditional
# language, mailing provisions and exceptions visible in the surrounding text.
PERIOD = re.compile(
    r"\b(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|"
    r"thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|"
    r"(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)(?:[- ](?:one|two|three|four|five|six|seven|eight|nine))?)"
    r"(?:\s*\(\d+\))?[- ]+(?:(?:business|calendar|court|working) )?(?:hours?|days?|weeks?|months?|years?)\b", re.I)
DATE = re.compile(
    r"\b(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? \d{1,2},? \d{4}"
    r"|\d{1,2}/\d{1,2}/\d{2,4}|\d{4}-\d{2}-\d{2})\b", re.I)


def candidates(body):
    for page, content in enumerate(body.split("\f"), 1):
        text = official.clean(content)
        for kind, regex in (("period", PERIOD), ("date", DATE)):
            for hit in regex.finditer(text):
                yield {"kind": kind, "value": hit.group(), "page": page,
                       "offset_in_normalized_page": hit.start(),
                       "context": text[max(0, hit.start()-240):hit.end()+240],
                       "status": "pending_review"}


def crawl(directory, offline=None):
    directory.mkdir(parents=True, exist_ok=False)
    report = {"mode": "unverified import" if offline else "public", "pages": []}
    seeds = {v["url"]: k for k, v in json.loads(collect.REGISTRY.read_text()).items()}
    queue = dict.fromkeys(seeds, (None, 0))
    if not offline:
        queue.update(dict.fromkeys(INDEXES, (None, 0)))
    try:
        read = offline or public_reader()
        for number in range(40):
            if number >= len(queue):
                break
            url = list(queue)[number]
            parent, depth = queue[url]
            row = dict(url=url, parent=parent, key=seeds.get(url), status="failed")
            report["pages"].append(row)
            try:
                raw, mime, stamp = read(url)
                body = collect.extract(row["key"], raw, mime)
                stem = f"page-{number:02}"
                filename = stem + (".pdf" if mime == "application/pdf" else ".html")
                (directory / filename).write_bytes(raw)
                (directory / (stem + ".txt")).write_text(body, encoding="utf-8")
                row.update(status="pending_review", file=filename, retrieved_at=stamp,
                           sha256=hashlib.sha256(raw).hexdigest())
                hits = list(islice(candidates(body), 201))
                row.update(candidates=hits[:200], truncated=len(hits) > 200)
                if depth < 2 and mime == "text/html":
                    for target in discover(url, raw):
                        if len(queue) >= 40:
                            report["limit_reached"] = True
                            break
                        queue.setdefault(target, (url, depth + 1))
            except (ValueError, OSError, subprocess.SubprocessError) as error:
                row["error"] = str(error)
                if not offline and (getattr(error, "code", None) in (401, 403, 429, 503)
                                    or "access challenge" in str(error)):
                    report["stopped"] = str(error)
                    break
    except (OSError, ValueError) as error:
        report["stopped"] = str(error)
    finally:
        (directory / "manifest.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def run(directory, batch=None, state_only=False):
    if state_only:
        directory.mkdir(parents=True, exist_ok=False)
        failed = False
    else:
        result = crawl(directory, browser.batch_reader(batch) if batch else None)
        failed = "stopped" in result or any(row["status"] == "failed" for row in result["pages"])
        print("Judiciary:", result.get("stopped", f"{len(result['pages'])} pages attempted"))
    if batch is None:
        state = official.gather(directory / "state")
        print("Official state passages:", sum(len(row.get("passages", [])) for row in state.values()))
        failed |= any(row["status"] == "failed" for row in state.values())
    return int(failed)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--batch", type=Path, help="Read a saved Judiciary batch offline")
    mode.add_argument("--state-only", action="store_true",
                      help="Only the Legislature, State Library and agency publications")
    args = cli.parse_args()
    raise SystemExit(run(args.directory, args.batch, args.state_only))
