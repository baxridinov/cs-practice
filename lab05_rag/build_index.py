#!/usr/bin/env python3
"""Построить embeddings-индекс по corpus.json.

Запуск:
    python build_index.py

На входе: corpus.json (список записей id/text/source).
На выходе: index.json (тот же список, но с полем embedding).

Векторы запрашиваются у OpenAI-совместимого сервера, адрес и модель
берутся из .env.  При пакетном запросе ответ API может прийти не в том
порядке, в котором отправлялись тексты, поэтому вектор сопоставляется с
записью по полю index ответа, а не по позиции в ответе.

Пример из задания: если отправить F07 и F12 в таком порядке, а первым
в ответе придёт элемент с index = 1, его вектор принадлежит F12.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(__file__).resolve().parent
CORPUS_PATH = ROOT / "corpus.json"
INDEX_PATH = ROOT / "index.json"
META_PATH = ROOT / "index_meta.json"
load_dotenv(ROOT / ".env")


def require_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise SystemExit(f"Не задана переменная окружения {name} в .env или в среде.")
    return value


def make_embedding_client() -> OpenAI:
    """Клиент для эмбеддингов; отдельные URL/ключ необязательны."""
    api_key = (os.getenv("EMBEDDING_API_KEY") or os.getenv("LLM_API_KEY") or "").strip()
    base_url = (os.getenv("EMBEDDING_BASE_URL") or os.getenv("LLM_BASE_URL") or "").strip()
    if not api_key:
        raise SystemExit("Не задан EMBEDDING_API_KEY или LLM_API_KEY.")
    if not base_url:
        raise SystemExit("Не задан EMBEDDING_BASE_URL или LLM_BASE_URL.")
    timeout = float(os.getenv("EMBEDDING_TIMEOUT_SECONDS", "120"))
    return OpenAI(api_key=api_key, base_url=base_url, timeout=timeout, max_retries=3)


def resolve_embedding_model(client: OpenAI) -> str:
    """Взять модель из .env или найти её в /v1/models."""
    model = os.getenv("EMBEDDING_MODEL", "").strip()
    if model:
        return model
    print("EMBEDDING_MODEL не задана, запрашиваю список моделей у сервера...")
    try:
        models = client.models.list()
    except Exception as exc:  # noqa: BLE001 - показываем пользователю причину
        raise SystemExit(
            "Не удалось получить список моделей через /v1/models. "
            "Заполните EMBEDDING_MODEL в .env вручную.\n"
            f"Причина: {exc}"
        ) from exc
    ids = sorted({m.id for m in models.data})
    markers = ("embed", "bge", "e5", "gte", "nomic", "jina")
    candidates = [name for name in ids if any(marker in name.lower() for marker in markers)]
    if len(candidates) == 1:
        print(f"Найдена модель эмбеддингов: {candidates[0]}")
        return candidates[0]
    listing = "\n".join(f"  - {name}" for name in ids) or "  (список пуст)"
    if not candidates:
        raise SystemExit(
            "EMBEDDING_MODEL пуста, и в списке /v1/models не найдено очевидной "
            "модели эмбеддингов.\nДоступные модели:\n" + listing
        )
    raise SystemExit(
        "EMBEDDING_MODEL пуста, и подходящих моделей несколько. Укажите нужную в .env:\n"
        + "\n".join(f"  - {name}" for name in candidates)
        + "\n\nДоступные модели:\n"
        + listing
    )


def load_corpus() -> list[dict]:
    if not CORPUS_PATH.exists():
        raise SystemExit(f"Файл corpus.json не найден: {CORPUS_PATH}")
    try:
        data = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"corpus.json содержит некорректный JSON: {exc}") from exc
    if not isinstance(data, list) or not data:
        raise SystemExit("corpus.json должен быть непустым списком записей.")
    seen: set[str] = set()
    for position, record in enumerate(data, start=1):
        if not isinstance(record, dict):
            raise SystemExit(f"Запись #{position} в corpus.json — не объект.")
        for field in ("id", "text", "source"):
            if not isinstance(record.get(field), str) or not record[field].strip():
                raise SystemExit(f"У записи #{position} нет непустого поля {field!r}.")
        if record["id"] in seen:
            raise SystemExit(f"Повторяющийся id в corpus.json: {record['id']}")
        seen.add(record["id"])
    if not 50 <= len(data) <= 100:
        print(
            f"Внимание: в корпусе {len(data)} фрагментов, "
            "а по условию нужно 50–100.",
            file=sys.stderr,
        )
    return data


def embedding_from(item):
    """Достать index и embedding из элемента ответа (объект или dict)."""
    if isinstance(item, dict):
        return item.get("index"), item.get("embedding")
    return getattr(item, "index", None), getattr(item, "embedding", None)


def main() -> int:
    corpus = load_corpus()
    client = make_embedding_client()
    model = resolve_embedding_model(client)
    document_prefix = os.getenv("DOCUMENT_PREFIX", "")
    batch_size = int(os.getenv("EMBEDDING_BATCH_SIZE", "16"))
    if batch_size < 1:
        raise SystemExit("EMBEDDING_BATCH_SIZE должно быть положительным числом.")

    results: list[dict] = []
    dimension: int | None = None
    for start in range(0, len(corpus), batch_size):
        batch = corpus[start : start + batch_size]
        inputs = [document_prefix + record["text"] for record in batch]
        try:
            response = client.embeddings.create(model=model, input=inputs)
        except Exception as exc:  # noqa: BLE001
            raise SystemExit(
                f"Ошибка запроса эмбеддингов для записей "
                f"{batch[0]['id']}–{batch[-1]['id']}:\n{exc}"
            ) from exc

        data = list(getattr(response, "data", None) or [])
        by_index: dict[int, list[float]] = {}
        for item in data:
            index, vector = embedding_from(item)
            if index is None or vector is None:
                continue
            # index — позиция текста внутри ЭТОГО запроса, не глобальный номер.
            by_index[int(index)] = [float(value) for value in vector]
        expected = set(range(len(batch)))
        if set(by_index) != expected:
            raise SystemExit(
                "Ответ API не содержит ожидаемый набор index. "
                f"Ожидалось {sorted(expected)}, получено {sorted(by_index)}."
            )
        for local_index, record in enumerate(batch):
            vector = by_index[local_index]
            if not vector:
                raise SystemExit(f"Пустой вектор для фрагмента {record['id']}.")
            if dimension is None:
                dimension = len(vector)
            elif len(vector) != dimension:
                raise SystemExit(
                    f"Разная размерность векторов: {dimension} и {len(vector)} "
                    f"(фрагмент {record['id']})."
                )
            results.append(
                {
                    "id": record["id"],
                    "text": record["text"],
                    "source": record["source"],
                    "embedding": vector,
                }
            )
        print(
            f"Готово {min(start + batch_size, len(corpus))}/{len(corpus)} "
            f"фрагментов (размерность {dimension}).",
            flush=True,
        )

    INDEX_PATH.write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    query_prefix = os.getenv("QUERY_PREFIX", "")
    META_PATH.write_text(
        json.dumps(
            {
                "embedding_model": model,
                "dimension": dimension,
                "fragments": len(results),
                "document_prefix": document_prefix,
                "query_prefix": query_prefix,
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    print(f"Записано {len(results)} векторов в {INDEX_PATH.name} (размерность {dimension}).")
    print("Проверка: dimensions =", {len(record["embedding"]) for record in results})
    print(f"Модель эмбеддингов: {model}")
    if query_prefix:
        print(f"QUERY_PREFIX={query_prefix!r}; DOCUMENT_PREFIX={document_prefix!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
