import hashlib
import json
import shutil
import pytest

from scripts import collect


@pytest.mark.parametrize("url", ["http://www.njcourts.gov/", "https://www.njcourts.gov.example/",
                                 "https://www.njcourts.gov@other.example/"])
def test_reject_foreign_origin(url):
    with pytest.raises(ValueError):
        collect.download(url)


def test_reject_block_pages():
    with pytest.raises(ValueError):
        collect.extract("1:3-1", b"Request unsuccessful 1:3-1" * 25, "text/html")
    with pytest.raises(ValueError):
        collect.extract("court_year_order", b"<html>", "application/pdf")


@pytest.mark.skipif(not shutil.which("pandoc"), reason="requires pandoc")
def test_mixed_batch(tmp_path, monkeypatch):
    data = b"<p>1:3-1 " + b"sample " * 50 + b"</p>"
    monkeypatch.setattr(collect, "download", lambda url: (data, "text/html"))
    dest = tmp_path / "batch"
    assert collect.collect(dest) == 1
    report = json.loads((dest / "manifest.json").read_text())
    assert report["1:3-1"]["status"] == "pending_review"
    assert report["1:3-1"]["sha256"] == hashlib.sha256(data).hexdigest()
    assert report["1:3-3"]["status"] == "failed"
    assert not (dest / "1_3-3.txt").exists()
    with pytest.raises(FileExistsError):
        collect.collect(dest)


@pytest.mark.skipif(not shutil.which("pandoc"), reason="requires pandoc")
def test_browser_import(tmp_path):
    import base64
    import subprocess
    import sys

    url = json.loads(collect.REGISTRY.read_text())["1:3-1"]["url"]
    raw = b"<p>1:3-1 " + b"sample " * 50 + b"</p>"
    record = dict(encoded=base64.b64encode(raw).decode(), mime="text/html",
                  time="2026-12-25T15:00:00.000Z")
    batch = tmp_path / "batch.json"
    second = json.loads(collect.REGISTRY.read_text())["1:3-3"]["url"]
    batch.write_text(json.dumps({url: record, second: dict(record, encoded="!"),
                                 "https://other.example": record}))
    dest = tmp_path / "review"
    result = subprocess.run([sys.executable, "scripts/browser.py", batch, dest])
    assert result.returncode == 1
    report = json.loads((dest / "manifest.json").read_text())
    assert report["1:3-1"]["origin"] == "unverified browser import"
    assert report["1:3-1"]["status"] == "pending_review"
    assert report["1:3-3"]["status"] == "failed"
    assert report["court_year_order"]["status"] == "failed"
    assert "https://other.example" not in report
