import hashlib
import shutil
from urllib.error import HTTPError

import pytest
from scripts import spider

ROOT = "https://www.njcourts.gov/attorneys/rules-of-court"


def test_links():
    page = b"""<a href="/notices/recess#section">order</a>
    <a href="https://example.org/notices/recess">recess</a>
    <a href="/notices/calendar" rel="nofollow">holiday</a>
    <a href="/attorneys/other">unrelated</a>"""
    assert list(spider.discover(ROOT, page)) == ["https://www.njcourts.gov/notices/recess"]
    assert not list(spider.discover(ROOT, page + b'<meta name="robots" content="NOFOLLOW">'))


@pytest.mark.skipif(not shutil.which("pandoc"), reason="requires pandoc")
def test_graph(tmp_path):
    child = "https://www.njcourts.gov/notices/recess"
    leaf = "https://www.njcourts.gov/notices/holiday"
    pages = {ROOT: b'Rules of Court <a href="/notices/recess">order</a>' * 30,
             child: b'<a href="/notices/holiday">Holiday</a> sample text ' * 30,
             leaf: b'<a href="/notices/recess">recess</a> sample text ' * 30}

    def read(url):
        if url not in pages:
            raise ValueError("missing")
        return pages[url], "text/html", "sample"

    result = spider.crawl(tmp_path / "review", read)
    rows = [row for row in result["pages"] if row["status"] == "pending_review"]
    assert [row["url"] for row in rows] == [ROOT, child, leaf]
    assert rows[-1]["parent"] == child
    assert rows[-1]["sha256"] == hashlib.sha256(pages[leaf]).hexdigest()


@pytest.mark.parametrize("code", [403, 429, 503])
def test_stop(monkeypatch, tmp_path, code):
    def read(url):
        raise HTTPError(url, code, "blocked", {}, None)
    monkeypatch.setattr(spider, "public_reader", lambda: read)
    result = spider.crawl(tmp_path / "review")
    assert len(result["pages"]) == 1
    assert str(code) in result["stopped"]
