"""Download the raw HTML pages used as corpus sources."""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "sources" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

SOURCES = {
    "py-tutorial-introduction": "https://docs.python.org/3/tutorial/introduction.html",
    "py-tutorial-datastructures": "https://docs.python.org/3/tutorial/datastructures.html",
    "py-reference-expressions": "https://docs.python.org/3/reference/expressions.html",
    "py-reference-datamodel": "https://docs.python.org/3/reference/datamodel.html",
    "py-library-stdtypes": "https://docs.python.org/3/library/stdtypes.html",
    "py-library-copy": "https://docs.python.org/3/library/copy.html",
    "py-library-functions": "https://docs.python.org/3/library/functions.html",
    "py-library-itertools": "https://docs.python.org/3/library/itertools.html",
    "py-faq-programming": "https://docs.python.org/3/faq/programming.html",
    "realpython-copying-python-objects": "https://realpython.com/copying-python-objects/",
    "realpython-python-list": "https://realpython.com/python-list/",
}


def fetch(url: str, dest: Path) -> tuple[str, str]:
    if dest.exists() and dest.stat().st_size > 1000:
        return "cached", url
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
            ),
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=40) as resp:
            data = resp.read()
        dest.write_bytes(data)
        return f"ok ({len(data)} bytes)", url
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return f"ERROR {exc}", url


def main() -> int:
    manifest = []
    failed = 0
    for name, url in SOURCES.items():
        dest = RAW / f"{name}.html"
        status, _ = fetch(url, dest)
        manifest.append({"name": name, "url": url, "file": dest.name, "status": status})
        print(f"{name:40s} {status}")
        if status.startswith("ERROR"):
            failed += 1
    (ROOT / "sources" / "download_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
