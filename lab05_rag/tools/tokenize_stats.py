#!/usr/bin/env python3
"""Проверить длины фрагментов и бюджет запроса токенизатором Qwen3.8.

Использует HTTP-эндпоинт vLLM /tokenize (не /v1/embeddings).  Результаты
дописываются в corpus_stats.json: к оценкам добавляются точные значения.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import ask  # noqa: E402

load_dotenv(ROOT / ".env")


def tokenize(prompt: str | None = None, messages: list[dict] | None = None) -> dict:
    base = (os.getenv("LLM_BASE_URL") or "").rstrip("/")
    if base.endswith("/v1"):
        base = base[:-3]
    model = os.getenv("LLM_MODEL", "")
    key = os.getenv("LLM_API_KEY", "")
    if not base or not model or not key:
        raise SystemExit("Нужны LLM_BASE_URL, LLM_MODEL и LLM_API_KEY.")
    payload: dict = {"model": model}
    if messages is not None:
        payload["messages"] = messages
        payload["add_generation_prompt"] = True
    else:
        payload["prompt"] = prompt
    request = urllib.request.Request(
        base + "/tokenize",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + key},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.loads(response.read().decode("utf-8"))


def main() -> int:
    corpus = json.loads((ROOT / "corpus.json").read_text(encoding="utf-8"))
    stats = json.loads((ROOT / "corpus_stats.json").read_text(encoding="utf-8"))
    fragment_stats = {item["id"]: item for item in stats.get("fragment_stats", [])}
    counts: dict[str, int] = {}
    for record in corpus:
        result = tokenize(prompt=record["text"])
        counts[record["id"]] = int(result["count"])
        if record["id"] in fragment_stats:
            fragment_stats[record["id"]]["tokens_actual"] = int(result["count"])
    values = list(counts.values())
    tokenizer_base = (os.getenv("LLM_BASE_URL") or "").rstrip("/")
    if tokenizer_base.endswith("/v1"):
        tokenizer_base = tokenizer_base[:-3]
    stats.update(
        {
            "tokenizer_model": os.getenv("LLM_MODEL"),
            "tokenizer_endpoint": tokenizer_base + "/tokenize",
            "actual_token_min": min(values),
            "actual_token_max": max(values),
            "actual_token_total": sum(values),
            "actual_short_fragments_under_150": [k for k, v in counts.items() if v < 150],
            "actual_long_fragments_over_300": [k for k, v in counts.items() if v > 300],
            "fragment_stats": [fragment_stats[record["id"]] for record in corpus if record["id"] in fragment_stats],
        }
    )

    results_path = ROOT / "results" / "all.json"
    if results_path.exists():
        results = json.loads(results_path.read_text(encoding="utf-8"))
        limit = int(os.getenv("LLM_MAX_OUTPUT_TOKENS", "1500"))
        by_question = {}
        for entry in results:
            qid = entry["question_meta"]["id"]
            result = entry["result"]
            prompt_tokens = {}
            for kind, field in (("with_rag", "prompt_with_rag"), ("without_rag", "prompt_without_rag")):
                messages = [
                    {"role": "system", "content": ask.INSTRUCTION},
                    {"role": "user", "content": result[field]},
                ]
                prompt_tokens[kind] = int(tokenize(messages=messages)["count"])
            answer_tokens = {
                "with_rag": int(tokenize(prompt=result["answer_with_rag"])["count"]),
                "without_rag": int(tokenize(prompt=result["answer_without_rag"])["count"]),
            }
            by_question[qid] = {
                "prompt_tokens": prompt_tokens,
                "answer_tokens": answer_tokens,
                "max_total_with_answer_limit": max(prompt_tokens.values()) + limit,
            }
        max_input = max(item["prompt_tokens"][kind] for item in by_question.values() for kind in ("with_rag", "without_rag"))
        stats["token_budget"] = {
            "answer_token_limit": limit,
            "budget_limit": 4000,
            "max_prompt_tokens": max_input,
            "max_total_with_answer_limit": max_input + limit,
            "by_question": by_question,
        }

    (ROOT / "corpus_stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"Фрагменты: {len(values)}, токены: {min(values)}–{max(values)}, всего {sum(values)}; "
        f"<150: {stats['actual_short_fragments_under_150']}; >300: {stats['actual_long_fragments_over_300']}"
    )
    if "token_budget" in stats:
        tb = stats["token_budget"]
        print(
            f"Максимум prompt-токенов: {tb['max_prompt_tokens']}; "
            f"с лимитом ответа: {tb['max_total_with_answer_limit']} "
            f"при бюджете {tb['budget_limit']}."
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
