#!/usr/bin/env python3
"""Прогнать четыре вопроса из questions.json через ask.py.

Результаты сохраняются в results/Q1.json ... results/Q4.json, а затем
собираются в results/all.json.  Скрипт не обращается к модели напрямую:
он запускает тот же ask.py, который студент запускает вручную.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
QUESTIONS_PATH = ROOT / "questions.json"
RESULTS_DIR = ROOT / "results"


def main() -> int:
    if not (ROOT / "index.json").exists():
        print("Сначала выполните: python build_index.py", file=sys.stderr)
        return 2
    questions = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    RESULTS_DIR.mkdir(exist_ok=True)
    failures = []
    combined = []
    for item in questions:
        question = item["question"]
        out_path = RESULTS_DIR / f"{item['id']}.json"
        print("\n" + "#" * 78)
        print(f"# {item['id']} ({item['type']}): {question}")
        print("#" * 78, flush=True)
        command = [sys.executable, str(ROOT / "ask.py"), question, "--json-out", str(out_path)]
        completed = subprocess.run(command, cwd=ROOT, check=False)
        if completed.returncode != 0 or not out_path.exists():
            failures.append(item["id"])
            print(f"ОШИБКА: {item['id']} завершился с кодом {completed.returncode}.", file=sys.stderr)
            continue
        result = json.loads(out_path.read_text(encoding="utf-8"))
        combined.append({"question_meta": item, "result": result})

    (RESULTS_DIR / "all.json").write_text(
        json.dumps(combined, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print("\n" + "=" * 78)
    print(f"Успешно: {len(combined)} из {len(questions)}. Результаты: {RESULTS_DIR}")
    if failures:
        print("Не выполнены: " + ", ".join(failures), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
