"""Build corpus.json from the downloaded Python documentation pages.

The corpus is a curated set of 150-300-token fragments about Python sequence
slicing, list copying, and mutability.  Every fragment keeps the section
heading so it can be understood without the rest of the document.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from docblocks import (  # noqa: E402
    RAW,
    clean,
    estimate_tokens,
    iter_blocks,
    section_blocks,
    section_by_id,
)
from lxml import html  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CORPUS_PATH = ROOT / "corpus.json"
STATS_PATH = ROOT / "corpus_stats.json"

PAGES = {
    "py-library-stdtypes": ("Python 3.15.3 documentation", "https://docs.python.org/3/library/stdtypes.html"),
    "py-reference-expressions": ("Python 3.15.3 documentation", "https://docs.python.org/3/reference/expressions.html"),
    "py-reference-datamodel": ("Python 3.15.3 documentation", "https://docs.python.org/3/reference/datamodel.html"),
    "py-tutorial-introduction": ("Python 3.15.3 documentation", "https://docs.python.org/3/tutorial/introduction.html"),
    "py-tutorial-datastructures": ("Python 3.15.3 documentation", "https://docs.python.org/3/tutorial/datastructures.html"),
    "py-faq-programming": ("Python 3.15.3 documentation", "https://docs.python.org/3/faq/programming.html"),
    "py-library-copy": ("Python 3.15.3 documentation", "https://docs.python.org/3/library/copy.html"),
    "py-library-functions": ("Python 3.15.3 documentation", "https://docs.python.org/3/library/functions.html"),
    "py-library-itertools": ("Python 3.15.3 documentation", "https://docs.python.org/3/library/itertools.html"),
    "realpython-copying-python-objects": ("Real Python", "https://realpython.com/copying-python-objects/"),
    "realpython-python-list": ("Real Python", "https://realpython.com/python-list/"),
}

# (page, kind, anchor/heading id, block indices or None for all blocks)
ITEMS = [
    ("py-library-stdtypes", "section", "common-sequence-operations", [0, 1, 4, 9, 10, 11, 12, 13, 14, 15]),
    ("py-library-stdtypes", "section", "mutable-sequence-types", [0, 1, 2, 4, 5, 9, 11, 13, 15, 17]),
    ("py-library-stdtypes", "section", "ranges", [0, 3, 4, 5, 6, 8]),
    ("py-reference-expressions", "section", "subscriptions-and-slicings", list(range(12))),
    ("py-reference-datamodel", "section", "objects-values-and-types", [3, 4, 9, 10]),
    ("py-tutorial-introduction", "section", "text", list(range(21, 44))),
    ("py-tutorial-introduction", "section", "lists", list(range(20))),
    ("py-tutorial-datastructures", "section", "the-del-statement", list(range(5))),
    ("py-tutorial-datastructures", "section", "tuples-and-sequences", [2, 3, 4, 7, 9]),
    ("py-faq-programming", "section", "why-did-changing-list-y-also-change-list-x", list(range(16))),
    ("py-faq-programming", "section", "how-do-i-copy-an-object-in-python", list(range(5))),
    ("py-faq-programming", "section", "how-do-i-modify-a-string-in-place", [0, 1]),
    ("py-faq-programming", "section", "what-s-a-negative-index", [0, 1]),
    ("py-faq-programming", "section", "how-do-i-create-a-multidimensional-list", list(range(12))),
    (
        "py-library-copy",
        "section",
        "module-copy",
        [1, 3, 4, 5, 6, 7, 8, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 23, 25, 27, 28, 30],
    ),
    ("py-library-functions", "dl", "slice", None),
    ("py-library-itertools", "dl", "itertools.islice", None),
    ("realpython-copying-python-objects", "rp", "pythons-reference-binding", [0, 1, 2, 4, 8, 10, 15]),
    (
        "realpython-copying-python-objects",
        "rp",
        "shallow-copy-duplicating-object-references",
        [0, 2, 3, 5, 7, 10, 11],
    ),
    (
        "realpython-copying-python-objects",
        "rp",
        "exposing-the-pitfalls-of-shallow-copying",
        [0, 1, 3, 4, 5, 12, 13],
    ),
    (
        "realpython-copying-python-objects",
        "rp",
        "deep-copy-creating-independent-clones",
        [0, 2, 4, 6, 9],
    ),
    (
        "realpython-copying-python-objects",
        "rp",
        "slicing-a-python-sequence",
        [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 19, 20, 21, 22, 23, 27],
    ),
    (
        "realpython-python-list",
        "rp",
        "retrieving-multiple-items-from-a-list-slicing",
        [0, 2, 5, 6, 7, 8, 9, 10, 11, 26, 27, 28, 29, 31, 32, 36],
    ),
    (
        "realpython-python-list",
        "rp",
        "shallow-copies-of-a-list",
        [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 16, 19],
    ),
    ("realpython-python-list", "rp", "deep-copies-of-a-list", [0, 2, 4, 5, 7, 9, 10, 12]),
]

NOISE = re.compile(r"^(Remove ads|Interactive diagram|Exercise:|Solution:)", re.IGNORECASE)


def get_blocks(doc, page: str, kind: str, anchor: str):
    if kind == "section":
        section = section_by_id(doc, anchor)
        path, blocks = section_blocks(section)
        return path, blocks
    if kind == "dl":
        dt = doc.xpath(f"//dt[@id='{anchor}']")
        if not dt:
            raise KeyError(f"dt #{anchor} on {page}")
        dl = dt[0].getparent()
        blocks = list(iter_blocks(dl))
        # parent section heading (h1)
        sec = dl
        while sec is not None and sec.tag != "section":
            sec = sec.getparent()
        path = []
        if sec is not None:
            hs = sec.xpath("./h1")
            if hs:
                path.append(clean(hs[0].text_content()).rstrip("¶").strip())
        path.append(clean(dt[0].text_content()).rstrip("¶").strip())
        return path, blocks
    if kind == "rp":
        head = doc.xpath(f"//*[@id='{anchor}']")
        if not head:
            raise KeyError(f"heading #{anchor} on {page}")
        head = head[0]
        sec = head.getparent()
        blocks = list(iter_blocks(sec))
        path = []
        h1s = doc.xpath("//main//h1")
        if h1s:
            path.append(clean(h1s[0].text_content()).rstrip("¶").strip())
        ancestors = []
        node = sec
        while node is not None:
            if node.tag == "section":
                hs = node.xpath("./h1|./h2|./h3|./h4|./h5|./h6")
                if hs:
                    ancestors.append(clean(hs[0].text_content()).rstrip("¶").strip())
            node = node.getparent()
        for title in reversed(ancestors):
            if title and (not path or title != path[0]):
                path.append(title)
        own = clean(head.text_content()).rstrip("¶").strip()
        if own and own != path[-1]:
            path.append(own)
        out = []
        for item in path:
            if not out or out[-1] != item:
                out.append(item)
        return out, blocks
    raise ValueError(kind)


def split_block(text: str, max_tokens: int) -> list[str]:
    if estimate_tokens(text) <= max_tokens:
        return [text]
    sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9(“\"'])", text)
    pieces: list[str] = []
    cur = ""
    for sentence in sentences:
        if estimate_tokens(sentence) > max_tokens:
            # Very long sentence / code block: fall back to word packing.
            if cur:
                pieces.append(cur)
                cur = ""
            words = sentence.split()
            chunk = ""
            for word in words:
                candidate = f"{chunk} {word}".strip()
                if chunk and estimate_tokens(candidate) > max_tokens:
                    pieces.append(chunk)
                    chunk = word
                else:
                    chunk = candidate
            if chunk:
                pieces.append(chunk)
            continue
        candidate = f"{cur} {sentence}".strip()
        if cur and estimate_tokens(candidate) > max_tokens:
            pieces.append(cur)
            cur = sentence
        else:
            cur = candidate
    if cur:
        pieces.append(cur)
    return pieces


def group_cost(total: int) -> float:
    if 150 <= total <= 300:
        return 0.0
    if total > 300:
        return 1_000_000.0
    return 400.0 + (150 - total) * 2.0


def partition(units: list[str], heading_tokens: int) -> list[str]:
    n = len(units)
    if n == 0:
        return []
    INF = float("inf")
    dp = [INF] * (n + 1)
    prev = [-1] * (n + 1)
    dp[0] = 0.0
    unit_tokens = [estimate_tokens(u) for u in units]
    for i in range(n):
        if dp[i] == INF:
            continue
        total = heading_tokens
        for j in range(i, n):
            total += unit_tokens[j]
            if total > 300:
                break
            cost = dp[i] + group_cost(total) + 1.0
            if cost < dp[j + 1]:
                dp[j + 1] = cost
                prev[j + 1] = i
    if prev[n] == -1:
        # Fallback: one unit per fragment (should not happen after splitting).
        return units
    groups = []
    i = n
    while i > 0:
        j = prev[i]
        groups.append("\n\n".join(units[j:i]))
        i = j
    groups.reverse()
    return groups


def main() -> int:
    docs = {}
    corpus = []
    stats = []
    seq = 0
    for page, kind, anchor, indices in ITEMS:
        if page not in docs:
            docs[page] = html.parse(str(RAW / f"{page}.html"))
        path, blocks = get_blocks(docs[page], page, kind, anchor)
        if indices is not None:
            blocks = [blocks[i] for i in indices]
        blocks = [b for b in blocks if not NOISE.match(b.strip())]
        blocks = [b for b in blocks if b.strip()]
        heading = " / ".join(path)
        # The section heading itself is enough context inside a fragment;
        # the full path stays in the source metadata.
        prefix = path[-1] if path else ""
        heading_tokens = estimate_tokens(prefix)
        max_content = max(60, 300 - heading_tokens)
        units = []
        for block in blocks:
            units.extend(split_block(block, max_content))
        fragments = partition(units, heading_tokens)
        label, url = PAGES[page]
        # URL с точным якорем лежит в sources/SOURCES.md и в отчёте;
        # в поле source хранится название источника, совпадающее с отчётом.
        source = f"{label}: {heading}"
        for fragment in fragments:
            seq += 1
            fid = f"F{seq:02d}"
            text = f"{prefix}\n\n{fragment}"
            corpus.append({"id": fid, "text": text, "source": source})
            stats.append(
                {
                    "id": fid,
                    "tokens_estimate": estimate_tokens(text),
                    "words": len(text.split()),
                    "heading": heading,
                    "source": source,
                }
            )
    CORPUS_PATH.write_text(json.dumps(corpus, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    token_counts = [s["tokens_estimate"] for s in stats]
    report = {
        "fragments": len(corpus),
        "sources": len({c["source"] for c in corpus}),
        "token_estimate_min": min(token_counts),
        "token_estimate_max": max(token_counts),
        "token_estimate_total": sum(token_counts),
        "short_fragments_under_150": [s["id"] for s in stats if s["tokens_estimate"] < 150],
        "long_fragments_over_300": [s["id"] for s in stats if s["tokens_estimate"] > 300],
        "fragment_stats": stats,
    }
    STATS_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "fragment_stats"}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
