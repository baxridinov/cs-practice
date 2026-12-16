#!/usr/bin/env python3
"""Поиск по index.json и сравнение ответов модели с RAG и без RAG.

Запуск:
    python ask.py "Можно ли присвоить срезу список другой длины?"
    python ask.py                       # вопрос будет запрошен интерактивно
    python ask.py "вопрос" --json-out result.json

Вопрос эмбеддится той же моделью, что и фрагменты при построении индекса.
Затем выбираются три фрагмента с максимальным косинусным сходством.
Для генератора делаются два независимых запроса через Responses API:
с тремя найденными фрагментами и без них.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(__file__).resolve().parent
INDEX_PATH = ROOT / "index.json"
META_PATH = ROOT / "index_meta.json"
load_dotenv(ROOT / ".env")

INSTRUCTION = (
    "Ты — учебный ассистент. Отвечай на русском языке и по существу заданного вопроса. "
    "Если в сообщении переданы фрагменты корпуса, опирайся на них и после каждого "
    "утверждения, взятого из фрагмента, указывай его идентификатор в квадратных "
    "скобках, например [F05]. Если переданных фрагментов недостаточно для ответа, "
    "прямо скажи, каких именно сведений не хватает, и не выдавай догадку за факт из "
    "корпуса. Если фрагменты не переданы, ответь на вопрос по своим знаниям и не "
    "ссылайся на несуществующие фрагменты."
)


def make_embedding_client() -> OpenAI:
    api_key = (os.getenv("EMBEDDING_API_KEY") or os.getenv("LLM_API_KEY") or "").strip()
    base_url = (os.getenv("EMBEDDING_BASE_URL") or os.getenv("LLM_BASE_URL") or "").strip()
    if not api_key or not base_url:
        raise SystemExit("Не заданы EMBEDDING_API_KEY/LLM_API_KEY или EMBEDDING_BASE_URL/LLM_BASE_URL.")
    timeout = float(os.getenv("EMBEDDING_TIMEOUT_SECONDS", "120"))
    return OpenAI(api_key=api_key, base_url=base_url, timeout=timeout, max_retries=3)


def make_llm_client() -> OpenAI:
    api_key = os.getenv("LLM_API_KEY", "").strip()
    base_url = os.getenv("LLM_BASE_URL", "").strip()
    if not api_key or not base_url:
        raise SystemExit("Не заданы LLM_API_KEY или LLM_BASE_URL.")
    timeout = float(os.getenv("LLM_TIMEOUT_SECONDS", "180"))
    return OpenAI(api_key=api_key, base_url=base_url, timeout=timeout, max_retries=3)


def load_meta() -> dict:
    if not META_PATH.exists():
        return {}
    try:
        return json.loads(META_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def resolve_embedding_model(client: OpenAI, meta: dict) -> str:
    model = os.getenv("EMBEDDING_MODEL", "").strip()
    meta_model = str(meta.get("embedding_model", "")).strip()
    if model:
        if meta_model and model != meta_model:
            print(
                "Внимание: index.json построен моделью "
                f"{meta_model!r}, а в .env указана {model!r}. "
                "Пересоберите индекс, если меняли модель.",
                file=sys.stderr,
            )
        return model
    if meta_model:
        return meta_model
    print("EMBEDDING_MODEL не задана, запрашиваю список моделей у сервера...")
    try:
        ids = sorted({m.id for m in client.models.list().data})
    except Exception as exc:  # noqa: BLE001
        raise SystemExit(
            "Не удалось получить список моделей. Укажите EMBEDDING_MODEL в .env.\n"
            f"Причина: {exc}"
        ) from exc
    markers = ("embed", "bge", "e5", "gte", "nomic", "jina")
    candidates = [name for name in ids if any(marker in name.lower() for marker in markers)]
    if len(candidates) == 1:
        print(f"Найдена модель эмбеддингов: {candidates[0]}")
        return candidates[0]
    listing = "\n".join(f"  - {name}" for name in ids) or "  (список пуст)"
    raise SystemExit(
        "Не удалось однозначно выбрать модель эмбеддингов. "
        "Укажите EMBEDDING_MODEL в .env.\nДоступные модели:\n" + listing
    )


def load_index() -> list[dict]:
    if not INDEX_PATH.exists():
        raise SystemExit(f"Файл index.json не найден: {INDEX_PATH}. Сначала запустите build_index.py.")
    try:
        data = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"index.json содержит некорректный JSON: {exc}") from exc
    if not isinstance(data, list) or not data:
        raise SystemExit("index.json должен быть непустым списком записей.")
    for position, record in enumerate(data, start=1):
        if not isinstance(record, dict):
            raise SystemExit(f"Запись #{position} в index.json — не объект.")
        for field in ("id", "text", "source", "embedding"):
            if field not in record:
                raise SystemExit(f"В записи #{position} index.json нет поля {field!r}.")
        vector = record["embedding"]
        if not isinstance(vector, list) or not vector:
            raise SystemExit(f"Пустой или некорректный embedding у записи {record.get('id')}.")
    return data


def embed_query(client: OpenAI, model: str, question: str) -> np.ndarray:
    prefix = os.getenv("QUERY_PREFIX", "")
    response = client.embeddings.create(model=model, input=[prefix + question])
    if not response.data:
        raise SystemExit("Сервер не вернул вектор для вопроса.")
    return np.asarray(response.data[0].embedding, dtype=np.float64)


def cosine_scores(query: np.ndarray, records: list[dict]) -> list[tuple[float, dict]]:
    query_norm = float(np.linalg.norm(query))
    if query_norm == 0.0:
        raise SystemExit("Вектор вопроса нулевой, косинус не определён.")
    query_unit = query / query_norm
    scored: list[tuple[float, dict]] = []
    for record in records:
        vector = np.asarray(record["embedding"], dtype=np.float64)
        if vector.shape != query.shape:
            raise SystemExit(
                f"Размерность вектора {record['id']} ({vector.shape[0]}) не совпадает "
                f"с размерностью вектора вопроса ({query.shape[0]}). "
                "Пересоберите индекс той же моделью эмбеддингов."
            )
        norm = float(np.linalg.norm(vector))
        if norm == 0.0:
            raise SystemExit(f"Нулевой вектор у фрагмента {record['id']}.")
        # Сортировка идёт по полному значению; округляем только при печати.
        scored.append((float(np.dot(query_unit, vector / norm)), record))
    scored.sort(key=lambda pair: (-pair[0], pair[1]["id"]))
    return scored


def rag_prompt(question: str, top: list[tuple[float, dict]]) -> str:
    blocks = "\n\n".join(f"[{record['id']}] {record['text']}" for _, record in top)
    return f"Вопрос: {question}\n\nФрагменты корпуса:\n{blocks}"


def plain_prompt(question: str) -> str:
    return f"Вопрос: {question}"


def response_text(response) -> str:
    # Qwen3.8 — reasoning-модель. В Responses API рассуждения приходят
    # отдельным элементом output с type="reasoning"; в отчёт и в ответ
    # пользователю должна попасть только итоговая часть message.
    parts: list[str] = []
    for item in getattr(response, "output", []) or []:
        if getattr(item, "type", None) != "message":
            continue
        for content in getattr(item, "content", []) or []:
            if getattr(content, "type", None) != "output_text":
                continue
            value = getattr(content, "text", None)
            if value:
                parts.append(value)
    return "\n".join(parts).strip()


def call_llm(client: OpenAI, model: str, input_text: str) -> str:
    """Один независимый вызов Responses API без общей истории сообщений."""
    max_tokens = int(os.getenv("LLM_MAX_OUTPUT_TOKENS", "1500"))
    # Отключаем режим рассуждений Qwen3.8: иначе reasoning расходует лимит
    # output-токенов, и итоговый ответ может обрезаться. Настройка одинакова
    # для обоих запросов — с RAG и без RAG.
    response = client.responses.create(
        model=model,
        instructions=INSTRUCTION,
        input=input_text,
        max_output_tokens=max_tokens,
        extra_body={"chat_template_kwargs": {"enable_thinking": False}},
    )
    if getattr(response, "status", None) == "incomplete":
        raise RuntimeError(
            "Модель не успела закончить ответ (status=incomplete): "
            f"{getattr(response, 'incomplete_details', None)}"
        )
    text = response_text(response)
    if not text:
        raise RuntimeError(
            "В ответе модели нет итогового message с output_text. "
            "Проверьте, что режим рассуждений отключён и лимит output-токенов достаточен."
        )
    return text


def main() -> int:
    parser = argparse.ArgumentParser(description="Поиск по корпусу и сравнение ответов с RAG и без RAG.")
    parser.add_argument("question", nargs="*", help="Вопрос; если не указан, будет запрошен ввод.")
    parser.add_argument("--json-out", type=Path, default=None, help="Куда сохранить результат запуска в JSON.")
    args = parser.parse_args()

    question = " ".join(args.question).strip()
    if not question:
        try:
            question = input("Введите вопрос: ").strip()
        except EOFError:
            raise SystemExit("Вопрос не введён.")
    if not question:
        raise SystemExit("Пустой вопрос.")

    meta = load_meta()
    index = load_index()
    embedding_client = make_embedding_client()
    embedding_model = resolve_embedding_model(embedding_client, meta)

    meta_query_prefix = meta.get("query_prefix")
    env_query_prefix = os.getenv("QUERY_PREFIX", "")
    if meta_query_prefix is not None and meta_query_prefix != env_query_prefix:
        print(
            "Внимание: QUERY_PREFIX в .env не совпадает с сохранённым при сборке индекса "
            f"({env_query_prefix!r} != {meta_query_prefix!r}).",
            file=sys.stderr,
        )

    query_vector = embed_query(embedding_client, embedding_model, question)
    scored = cosine_scores(query_vector, index)
    top = scored[:3]

    print("=" * 72)
    print(f"Вопрос: {question}")
    print("=" * 72)
    print("\nНайденные фрагменты (топ-3):\n")
    for rank, (score, record) in enumerate(top, start=1):
        print(f"{rank}. {record['id']}  оценка: {score:.3f}")
        print(f"   источник: {record['source']}")
        print(f"   текст:\n{record['text']}\n")

    prompt_with_rag = rag_prompt(question, top)
    prompt_without_rag = plain_prompt(question)

    print("=" * 72)
    print("Текст запроса С RAG (до отправки):\n")
    print(prompt_with_rag)
    print("\n" + "=" * 72)
    print("Текст запроса БЕЗ RAG (до отправки):\n")
    print(prompt_without_rag)
    print("=" * 72)

    llm_model = os.getenv("LLM_MODEL", "").strip()
    if not llm_model:
        raise SystemExit("Не задана LLM_MODEL.")
    llm_client = make_llm_client()

    # Два отдельных обращения. Никакой previous_response_id и никакой общей
    # истории: второй вызов не видит фрагменты и ответ первого.
    answer_with_rag = call_llm(llm_client, llm_model, prompt_with_rag)
    answer_without_rag = call_llm(llm_client, llm_model, prompt_without_rag)

    print("=" * 72)
    print("ОТВЕТ С RAG:\n")
    print(answer_with_rag)
    print("\n" + "=" * 72)
    print("ОТВЕТ БЕЗ RAG:\n")
    print(answer_without_rag)
    print("=" * 72)

    if args.json_out:
        payload = {
            "question": question,
            "embedding_model": embedding_model,
            "llm_model": llm_model,
            "retrieved": [
                {
                    "id": record["id"],
                    "score": score,
                    "score_display": f"{score:.3f}",
                    "source": record["source"],
                    "text": record["text"],
                }
                for score, record in top
            ],
            "prompt_with_rag": prompt_with_rag,
            "prompt_without_rag": prompt_without_rag,
            "answer_with_rag": answer_with_rag,
            "answer_without_rag": answer_without_rag,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        args.json_out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Результат сохранён: {args.json_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
