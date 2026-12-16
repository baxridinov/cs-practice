"""Helpers for extracting readable blocks from Python docs HTML pages."""
from __future__ import annotations

import re
from pathlib import Path
from lxml import html

RAW = Path(__file__).resolve().parents[1] / "sources" / "raw"


def clean(text: str) -> str:
    return re.sub(r"[ \t\r\f\v]+", " ", re.sub(r"\n\s*\n+", "\n", text)).strip()


def element_text(el) -> str:
    if el.tag == "pre":
        return el.text_content().strip()
    return re.sub(r"\s+", " ", el.text_content()).strip()


def iter_blocks(container):
    """Yield readable text blocks from a docs <section>, skipping nested sections."""
    for child in container:
        tag = child.tag if isinstance(child.tag, str) else ""
        if tag in ("script", "style", "nav", "h1", "h2", "h3", "h4", "h5", "h6"):
            continue
        if tag == "section":
            continue
        if tag == "table":
            rows = []
            for tr in child.xpath(".//tr"):
                cells = [re.sub(r"\s+", " ", td.text_content()).strip() for td in tr.xpath("./th|./td")]
                cells = [c for c in cells if c]
                if cells:
                    rows.append(" | ".join(cells))
            if rows:
                yield "\n".join(rows)
            continue
        if tag in ("ul", "ol", "dl"):
            yield from iter_blocks(child)
            continue
        if tag in ("li",):
            text = element_text(child)
            if text:
                yield "• " + text
            continue
        if tag in ("dt", "dd", "p", "pre", "blockquote", "summary"):
            text = element_text(child)
            if text:
                yield text
            continue
        if tag in ("div", "details", "tbody", "thead", "tr", "td", "th", "figure"):
            # Wrapper elements: look inside.  ``highlight`` divs contain <pre>.
            yield from iter_blocks(child)
            continue
        text = element_text(child)
        if text:
            yield text


def heading_path(section) -> list[str]:
    parts = []
    node = section
    while node is not None:
        if node.tag == "section" and node.get("id") is not None:
            for h in node.xpath("./h1|./h2|./h3|./h4|./h5|./h6"):
                t = re.sub(r"\s+", " ", h.text_content()).strip().rstrip("¶").strip()
                if t:
                    parts.append(t)
                break
        node = node.getparent()
    return list(reversed(parts))


def section_by_id(doc, section_id):
    nodes = doc.xpath(f"//section[@id='{section_id}']")
    if not nodes:
        raise KeyError(section_id)
    return nodes[0]


def section_blocks(section):
    """Return (heading_path, blocks) for a section."""
    return heading_path(section), list(iter_blocks(section))


def estimate_tokens(text: str) -> int:
    """Rough token estimate: words and punctuation marks each count as ~1 token."""
    return len(re.findall(r"\w+|[^\w\s]", text))


if __name__ == "__main__":
    import sys

    page = sys.argv[1]
    sid = sys.argv[2]
    doc = html.parse(str(RAW / f"{page}.html"))
    section = section_by_id(doc, sid)
    path, blocks = section_blocks(section)
    print("HEADING:", " / ".join(path))
    print("BLOCKS:", len(blocks), "WORDS:", sum(len(b.split()) for b in blocks))
    for i, b in enumerate(blocks):
        print(f"--- block {i} ({estimate_tokens(b)} tok est) ---")
        print(b[:1500])
