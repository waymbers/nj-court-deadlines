"""Bounded discovery of NJ Judiciary review candidates."""
import argparse
import hashlib
import json
import re
import subprocess
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urldefrag, urljoin, urlsplit
from urllib.robotparser import RobotFileParser

if __package__:
    from . import browser, collect
else:
    import browser
    import collect

HOST = "www.njcourts.gov"
TOPIC = re.compile(r"rules?-of-court|court.year|recess|holiday|motion.calendar|"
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
                                      "/njcourts_rules_of_court/")):
            continue
        if TOPIC.search(label + " " + target) or (
                parts.path.lower().endswith(".pdf") and "/notices/" in url):
            yield target


def public_reader():
    rules = RobotFileParser()
    try:
        raw, mime = collect.download(f"https://{HOST}/robots.txt")
        if mime != "text/plain":
            raise ValueError("Cannot verify robots policy")
        rules.parse(raw.decode("utf-8-sig").splitlines())
    except HTTPError as exc:
        if exc.code != 404:
            raise
        rules.parse([])
    rate = rules.request_rate("*")
    delay = max(2, rules.crawl_delay("*") or 0, rate.seconds / rate.requests if rate else 0)

    def read(url):
        if not rules.can_fetch("*", url):
            raise PermissionError("Disallowed by robots.txt")
        time.sleep(delay)
        data, mime = collect.download(url)
        return data, mime, datetime.now(timezone.utc).isoformat()
    return read


def crawl(directory, offline=None):
    directory.mkdir(parents=True, exist_ok=False)
    report = {"mode": "unverified import" if offline else "public", "pages": []}
    seeds = {v["url"]: k for k, v in json.loads(collect.REGISTRY.read_text()).items()}
    queue = dict.fromkeys(seeds, (None, 0))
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


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--batch", type=Path)
    args = cli.parse_args()
    result = crawl(args.directory, browser.batch_reader(args.batch) if args.batch else None)
    print(json.dumps(result, indent=2))
    raise SystemExit(int("stopped" in result or any(
        row["status"] == "failed" for row in result["pages"])))
