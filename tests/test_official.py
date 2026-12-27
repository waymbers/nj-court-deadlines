import json
import subprocess
import sys
from pathlib import Path
from urllib.error import HTTPError

import pytest
from fastapi.testclient import TestClient

from nj_court_deadlines import get_deadline_evidence
from nj_court_deadlines.rest import app
from scripts import collect, official, spider

DATA = Path(__file__).parents[1] / "src/nj_court_deadlines/data/passages.json"
SNAPSHOT = json.loads(DATA.read_text(encoding="utf-8"))


def test_snapshot_provenance_and_durations():
    assert set(SNAPSHOT) == set(official.ROUTES)
    for key, record in SNAPSHOT.items():
        host, path, parent = official.ROUTES[key]
        assert record["url"] == f"https://{host}{path}"
        assert record["parent"] == parent
        assert len(bytes.fromhex(record["sha256"])) == 32
        if key in official.PROFILES:
            blocks = [(p["locator"], p["excerpt"]) for p in record["passages"]]
            assert official.matches(key, blocks) == record["passages"]
    result = get_deadline_evidence("foreclosure_mediation")
    assert {p["relation"] for p in result["passages"]} == {"within", "no less than"}
    assert result["status"] == "needs_review" and result["due_date"] is None
    assert not get_deadline_evidence("civil_answer")["passages"]


def test_not_hardcoded_and_no_scripts():
    source = SNAPSHOT["board"]
    phrase = source["passages"][0]["excerpt"].replace("45 days", "<em>37</em> days")
    raw = f"<script>{phrase}</script>\n<p>{phrase}</p>".encode()
    rows, _ = official.parse("board", source["url"], raw, "text/html")
    assert rows[0]["days"] == 37 and rows[0]["locator"] == "HTML line 2"
    with pytest.raises(ValueError, match="found 2"):
        official.parse("board", source["url"], raw + raw, "text/html")
    with pytest.raises(ValueError, match="edition"):
        official.check_identity("tax", [("p1", "Publication ANJ-1 Rev. 01/30")])


def test_cannot_fetch_unapproved_origins():
    with pytest.raises(ValueError):
        collect.download("https://www.nj.gov.example/", host="www.nj.gov.example")
    with pytest.raises(ValueError):
        collect.download("https://www.nj.gov@example.com/", host=official.GOV)
    with pytest.raises(ValueError):
        collect.download("https://njleg.state.nj.us/other", host="njleg.state.nj.us")


def test_parent_must_advertise_approved_link(tmp_path, monkeypatch):
    requests = []
    def read(url):
        requests.append(url)
        return b'<a href="https://example.com/appeals">Board</a>', "text/html", "test"
    monkeypatch.setattr(official, "reader", lambda host: read)
    monkeypatch.setattr(official, "ROUTES", {k: official.ROUTES[k] for k in ("labor", "board")})
    report = official.gather(tmp_path / "state")
    assert requests == [SNAPSHOT["labor"]["url"]]
    assert report["board"]["status"] == "failed"


def test_access_denial_isolated_by_publisher(tmp_path, monkeypatch):
    requested = []
    def read(url):
        requested.append(url)
        if url == SNAPSHOT["library"]["url"]:
            return f'<a href="{official.RULES}">Rules</a>'.encode(), "text/html", "test"
        raise HTTPError(url, 403, "denied", {}, None)
    monkeypatch.setattr(spider, "public_reader", lambda: read)
    monkeypatch.setattr(official, "reader", lambda host: read)
    path = tmp_path / "run"
    assert spider.run(path) == 1
    assert len(requested) == 4
    assert "403" in json.loads((path / "manifest.json").read_text())["stopped"]
    report = json.loads((path / "state/passages.json").read_text())
    assert report["library"]["rules_index_link"] == official.RULES
    assert "skipped" in report["mediation_law"]["error"]


def test_judiciary_source_candidates(tmp_path, monkeypatch):
    monkeypatch.setattr(collect, "extract", lambda *args:
                        "Except by order, file twenty-one (21) calendar days before the hearing."
                        "\fMarch 1, 2027. Submit within 2 business days.")
    result = spider.crawl(tmp_path / "cache", lambda url: (b"raw", "text/html", "test"))
    hits = result["pages"][0]["candidates"]
    assert [item["value"] for item in hits] == [
        "twenty-one (21) calendar days", "2 business days", "March 1, 2027"]
    assert hits[-1]["page"] == 2 and "Except by order" in hits[0]["context"]


def test_api_evidence_matches_cli():
    expected = get_deadline_evidence("opra_appeal")
    assert {p["day_type"] for p in expected["passages"]} == {"calendar", "unspecified"}
    assert TestClient(app).get("/v1/evidence?topic=opra_appeal").json() == expected
    output = subprocess.check_output(
        [sys.executable, "-m", "nj_court_deadlines.cli", "evidence", "opra_appeal"])
    assert json.loads(output) == expected
