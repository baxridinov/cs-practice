"""Сформировать sources/SOURCES.md из того же списка источников, что и корпус."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_corpus as bc  # noqa: E402
from lxml import html  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    docs = {}
    rows = []
    seen = set()
    for page, kind, anchor, _indices in bc.ITEMS:
        if page not in docs:
            docs[page] = html.parse(str(bc.RAW / f"{page}.html"))
        path, _blocks = bc.get_blocks(docs[page], page, kind, anchor)
        label, url = bc.PAGES[page]
        name = f"{label}: {' / '.join(path)}"
        if name in seen:
            continue
        seen.add(name)
        rows.append((name, f"{url}#{anchor}", f"sources/raw/{page}.html"))
    lines = [
        "# Источники корпуса",
        "",
        "Тема корпуса: **Python: срезы последовательностей, копирование и мутация списков**.",
        "",
        "Дата обращения к онлайн-источникам: **16.12.2026**.",
        "Страницы документации Python сохранены локально в `sources/raw/`; "
        "использованная версия документации — Python 3.15.3 (docs.python.org/3).",
        "",
        "Названия ниже дословно совпадают со значениями поля `source` в `corpus.json`.",
        "",
        "| № | Название источника (поле `source`) | Конкретная страница | Локальная копия |",
        "|---:|---|---|---|",
    ]
    for number, (name, url, raw) in enumerate(rows, start=1):
        name_md = name.replace("|", "\\|")
        lines.append(f"| {number} | {name_md} | {url} | `{raw}` |")
    lines += [
        "",
        "## Примечание",
        "",
        "Для ответа на вопрос Q4 (вне корпуса) как внешний источник использовался раздел "
        "о memory views: https://docs.python.org/3/library/stdtypes.html#memory-views "
        "(в корпус он намеренно не включён).",
        "",
    ]
    out = ROOT / "sources" / "SOURCES.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    (ROOT / "sources" / "sources.json").write_text(
        json.dumps(
            [{"name": name, "url": url, "raw": raw} for name, url, raw in rows],
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Записано {len(rows)} источников в {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
