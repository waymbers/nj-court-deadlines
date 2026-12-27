"""Extract review evidence from specific NJ publications. No calendar arithmetic."""
import hashlib
import json
import re
import subprocess
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.error import HTTPError
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

if __package__:
    from . import collect
else:
    import collect

GOV = "www.nj.gov"
LEG = "pub.njleg.gov"
LIB = "www.njstatelib.org"
COURTS = "www.njcourts.gov"
RULES = "https://www.njcourts.gov/attorneys/rules-of-court"
# Source paths are exact. Never put an arbitrary discovered URL onto the queue.
# Parent pages must actually advertise the approved child.
ROUTES = {
    "library": (LIB, "/research_library/legal_resources/nj_legal_resources/judiciary/", None),
    "opra_law": (LEG, "/bills/2024/PL24/16_.PDF", None),
    "mediation_law": (LEG, "/bills/2018/PL19/64_.PDF", None),
    "labor": (GOV, "/labor/myunemployment/appeals/", None),
    "board": (GOV, "/labor/myunemployment/appeals/boardofreview/", "labor"),
    "education": (GOV, "/education/legal/commissioner/2026decisions.shtml", None),
    "order": (GOV, "/education/legal/commissioner/2026/515-26.pdf", "education"),
    "council": (GOV, "/grc/laws/", None),
    "opra": (GOV, "/grc/laws/act/", "council"),
    "requestors": (GOV, "/grc/public/", None),
    "opra_faq": (GOV, "/grc/public/faqs/", "requestors"),
    "housing": (GOV, "/dca/hmfa/", None),
    "mediation": (GOV, "/dca/hmfa/homeowners/foreclosure-prevention/", "housing"),
    "taxation": (GOV, "/treasury/taxation/ot8.shtml", None),
    "tax": (GOV, "/treasury/taxation/pdf/pubs/sales/anj1.pdf", "taxation"),
}


def clean(text):
    return " ".join(text.split())


class Publication(HTMLParser):
    """Read NJ.gov paragraphs and list items, including collapsed FAQ answers."""
    def __init__(self):
        super().__init__()
        self.links = set()
        self.follow = True
        self.blocks = []
        self.active = None
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if tag in {"script", "style", "template", "noscript"}:
            self.hidden += 1
        if self.hidden:
            return
        if tag == "meta" and a.get("name", "").lower() == "robots":
            if re.search(r"\b(nofollow|none)\b", a.get("content", ""), re.I):
                self.follow = False
        if tag == "a" and a.get("href") and "nofollow" not in a.get("rel", "").lower():
            self.links.add(a["href"].strip())
        if tag in {"p", "li"}:
            self.active = (tag, self.getpos()[0], [])
        if tag == "br" and self.active:
            self.active[2].append(" ")

    def handle_data(self, data):
        if self.active and not self.hidden:
            self.active[2].append(data)

    def handle_endtag(self, tag):
        if tag in {"script", "style", "template", "noscript"}:
            self.hidden = max(0, self.hidden - 1)
        if self.active and tag == self.active[0] and not self.hidden:
            _, number, chunks = self.active
            self.blocks.append((f"HTML line {number}", clean("".join(chunks))))
            self.active = None

    def advertised(self, base):
        if not self.follow:
            return set()
        return {urljoin(base, href).split("#")[0].rstrip("/") for href in self.links}


def reader(host):
    robots = RobotFileParser()
    try:
        raw, mime = collect.download(f"https://{host}/robots.txt", host=host)
    except HTTPError as exc:
        # The Legislature publishes its policy on its separate state site.
        if (host == LEG and exc.code == 302 and
                exc.headers.get("Location") == "https://njleg.state.nj.us/robots.txt"):
            raw, mime = collect.download("https://njleg.state.nj.us/robots.txt",
                                         host="njleg.state.nj.us")
        elif exc.code == 404:
            raw, mime = b"", "text/plain"
        else:
            raise
    if mime != "text/plain" or b"<html" in raw.lower():
        raise ValueError("Cannot verify robots policy")
    robots.parse(raw.decode("utf-8-sig").splitlines())
    rate = robots.request_rate("*")
    delay = max(2, robots.crawl_delay("*") or 0, rate.seconds / rate.requests if rate else 0)

    def read(url):
        if not robots.can_fetch("*", url):
            raise PermissionError("Disallowed by robots.txt")
        time.sleep(delay)
        data, mime = collect.download(url, host=host)
        return data, mime, datetime.now(timezone.utc).isoformat()

    return read


# A pattern selects an exact excerpt within one PDF page or HTML block.
# The duration is parsed from that excerpt, never supplied by the profile.
DENIAL = r"A person who is denied access to a government record.{1,230}?date of denial:"
RENDERED = r"A decision of the council may be appealed to the Appellate Division.{1,160}?renders a decision\."
PROFILES = {
    "board": [
        ("labor_board_appeal", "Board of Review, Right to Further Appeal",
         r"Any interested party to a proceeding before the Board of Review.{1,230}?mailing date of the decision\.")
    ],
    "order": [
        ("education_appeal", "NJ Commissioner of Education 515-26, footnote 1",
         r"Under N\.J\.Ct\.R\. 2:4-1\(b\), a notice of appeal.{1,170}?mailing of this decision\.")
    ],
    "opra_law": [
        ("opra_denial", "P.L. 2024, c. 16, §3, N.J.S.A. 47:1A-6",
         DENIAL + r".{1,500}?filing an action in Superior Court.{1,500}?C\.47:1A-7\)\."),
        ("opra_appeal", "P.L. 2024, c. 16, §4, N.J.S.A. 47:1A-7(e)", RENDERED)
    ],
    "opra": [
        ("opra_denial", "GRC readable OPRA, C.47:1A-6 (September 3, 2024)", DENIAL),
        ("opra_appeal", "GRC readable OPRA, C.47:1A-7 (September 3, 2024)", RENDERED)
    ],
    "opra_faq": [
        ("opra_appeal", "GRC FAQ, Step 9",
         r"A final decision of the Council may be appealed to the Appellate Division.{1,140}?decision is rendered\.")
    ],
    "mediation_law": [
        ("foreclosure_mediation", "P.L. 2019, c. 64, §4(a), N.J.S.A. 2A:50-77",
         r"The courts shall provide the homeowner-borrower.{1,180}?to initiate mediation\.")
    ],
    "mediation": [
        ("foreclosure_mediation", "NJHMFA, Judiciary Mediation Program eligibility",
         r"Mediation must be requested within .{1,200}?directing the parties to mediation\.")
    ],
    "tax": [
        ("tax_appeal", "Division of Taxation ANJ-1, Appeal Rights, option 2 (Rev. 10/16)",
         r"File an appeal with the required fee to the Tax Court\..{1,150}?date of the determination;")
    ],
}
PERIOD = re.compile(r"\b(within|no less than) (\d+) (?:(calendar|business) )?days? "
                    r"((?:after|from|of|following) .+?)(?= unless | to initiate mediation|[.:;]|$)", re.I)


def matches(key, blocks):
    facts = []
    for group, authority, pattern in PROFILES.get(key, []):
        hits = [(at, m.group()) for at, block in blocks for m in re.finditer(pattern, block, re.I)]
        if len(hits) != 1:
            raise ValueError(f"Expected one {group} passage, found {len(hits)}")
        at, excerpt = hits[0]
        periods = PERIOD.findall(excerpt)
        if len(periods) != 1:
            raise ValueError(f"Ambiguous {group} period")
        relation, count, unit, trigger = periods[0]
        facts.append(dict(topic=group, authority=authority, locator=at, excerpt=excerpt,
                          relation=relation, days=int(count), day_type=unit or "unspecified",
                          trigger_phrase=trigger, status="pending_review"))
    return facts


# Do not keep a static edition label if a publisher replaces a document in place.
IDENTITY = {
    "order": ("515-26", "New Jersey Commissioner of Education", "December 21, 2026"),
    "tax": ("Publication ANJ-1", "Rev. 10/16"),
    "opra_law": ("P.L. 2024, CHAPTER 16", "C.47:1A-6", "C.47:1A-7", "Approved June 5, 2024"),
    "mediation_law": ("P.L. 2019, CHAPTER 64", "C.2A:50-77", "Approved April 29, 2019"),
    "opra": ("Effective September 3, 2024", "C.47:1A-6", "C.47:1A-7"),
    "opra_faq": ("Step 9:", "47:1A-7(e)"),
    "mediation": ("Mediation Program:", "Judiciary"),
}


def check_identity(key, blocks):
    text = " ".join(value for _, value in blocks)
    for marker in IDENTITY.get(key, ()):
        if marker not in text:
            raise ValueError(f"Check document or edition, missing {marker}")


def parse(key, url, raw, mime):
    if url.lower().endswith(".pdf"):
        if mime != "application/pdf":
            raise ValueError("Missing official PDF")
        text = collect.extract(None, raw, mime)
        blocks = [(f"PDF page {n}", clean(page)) for n, page in enumerate(text.split("\f"), 1)]
        check_identity(key, blocks)
        return matches(key, blocks), set()
    if mime != "text/html" or re.search(
        rb"request unsuccessful|incapsula incident|<title>[^<]*(?:access denied|crowdsec challenge)|verify you are human",
        raw, re.I
    ):
        raise ValueError("Missing HTML or access challenge")
    parser = Publication()
    parser.feed(raw.decode("utf-8-sig", errors="replace"))
    parser.close()
    check_identity(key, parser.blocks)
    return matches(key, parser.blocks), parser.advertised(url)


def gather(directory):
    directory.mkdir(parents=True, exist_ok=False)
    report, readers, blocked, links = {}, {}, set(), {}
    for key, (host, path, parent) in ROUTES.items():
        url = f"https://{host}{path}"
        row = report[key] = dict(url=url, parent=parent, status="failed")
        if host in blocked:
            row["error"] = "Publisher unavailable, skipped"
            continue
        if parent and url.rstrip("/") not in links.get(parent, set()):
            row["error"] = "Expected link missing from directory"
            continue
        try:
            if host not in readers:
                readers[host] = reader(host)
            raw, mime, stamp = readers[host](url)
            row.update(retrieved_at=stamp, sha256=hashlib.sha256(raw).hexdigest())
            facts, links[key] = parse(key, url, raw, mime)
            if key == "library":
                if RULES not in links[key]:
                    raise ValueError("Missing Judiciary rules link")
                row["rules_index_link"] = RULES
            row.update(status="pending_review" if facts else "directory", passages=facts)
            if mime == "application/pdf":
                (directory / (key + ".pdf")).write_bytes(raw)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            row["error"] = str(exc)
            if (host not in readers or getattr(exc, "code", None) in (401, 403, 429, 503)
                    or "access challenge" in str(exc)):
                blocked.add(host)
        print(key, row.get("error", row["status"]), flush=True)
    (directory / "passages.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report
