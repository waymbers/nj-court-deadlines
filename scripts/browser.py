"""Build a local bookmark or extract its untrusted public document batch."""
import base64
import json
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

if __package__:
    from .collect import LIMIT, REGISTRY, collect
else:
    from collect import LIMIT, REGISTRY, collect


def build():
    urls = [source["url"] for source in json.loads(REGISTRY.read_text()).values()]
    code = Path(__file__).with_suffix(".js").read_text()
    script = quote(f"void ({code})({json.dumps(urls)})", safe="")
    Path("nj-bookmark.html").write_text(
        '<meta charset="utf-8"><h1>NJ Courts public document collector</h1>'
        'Drag <a href="javascript:' + script + '">Collect NJ documents</a> '
        'to your bookmarks bar. Open the public '
        '<a href="https://www.njcourts.gov/attorneys/rules-of-court">rules page</a> '
        'while signed out and click the bookmark once. Keep the tab open until '
        'nj-batch.json downloads. Keep the file private until reviewed.'
    )


def batch_reader(path):
    batch = json.loads(path.read_bytes())
    if not isinstance(batch, dict):
        raise ValueError("Invalid batch")

    def read(url):
        item = batch.get(url)
        if not isinstance(item, dict):
            raise ValueError("No browser response")
        if "error" in item:
            raise ValueError("Browser request failed")
        if not all(isinstance(item.get(k), str) for k in ("encoded", "mime", "time")):
            raise ValueError("Invalid browser record")
        stamp = datetime.strptime(item["time"], "%Y-%m-%dT%H:%M:%S.%fZ")
        data = base64.b64decode(item["encoded"], validate=True)
        if len(data) > LIMIT:
            raise ValueError("Oversize")
        return data, item["mime"], stamp.isoformat() + "Z"

    return read


def import_batch(path, directory):
    return collect(directory, browser=batch_reader(path))


if __name__ == "__main__":
    if len(sys.argv) == 1:
        build()
    elif len(sys.argv) == 3:
        sys.exit(import_batch(Path(sys.argv[1]), Path(sys.argv[2])))
    else:
        sys.exit("Usage: python scripts/browser.py [nj-batch.json NEW_DIRECTORY]")
