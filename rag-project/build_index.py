"""Строит поисковый индекс: считает эмбеддинги фрагментов corpus.json в index.json.

Запуск:  python build_index.py
Нужен файл .env рядом со скриптом (LLM_API_KEY, LLM_BASE_URL, EMBEDDING_MODEL).
"""

import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

BASE_DIR = Path(__file__).resolve().parent
CORPUS_PATH = BASE_DIR / "corpus.json"
INDEX_PATH = BASE_DIR / "index.json"
BATCH_SIZE = 16


def require_env(name):
    """Вернуть значение переменной окружения или остановиться с понятной ошибкой."""
    value = os.environ.get(name, "").strip()
    if not value:
        raise SystemExit(f"Ошибка: в .env не задана переменная {name}")
    return value


def load_corpus():
    """Прочитать corpus.json и проверить обязательные поля."""
    records = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
    ids = [record["id"] for record in records]
    if len(ids) != len(set(ids)):
        raise SystemExit("Ошибка: в corpus.json повторяются id")
    for record in records:
        if not record.get("text") or not record.get("source"):
            raise SystemExit(f"Ошибка: у записи {record.get('id')} нет text или source")
    return records


def make_client():
    """Клиент OpenAI-совместимого API из значений .env."""
    return OpenAI(
        api_key=require_env("LLM_API_KEY"),
        base_url=require_env("LLM_BASE_URL"),
    )


def embed_texts(client, texts, model):
    """Получить эмбеддинги для списка текстов, сохранив порядок исходных записей."""
    vectors = [None] * len(texts)
    start = 0
    while start < len(texts):
        batch = texts[start : start + BATCH_SIZE]
        try:
            response = client.embeddings.create(model=model, input=batch)
            for item in response.data:
                # index в ответе показывает, какому тексту принадлежит вектор
                vectors[start + item.index] = list(item.embedding)
        except Exception as exc:  # noqa: BLE001
            print(f"  пакет из {len(batch)} текстов не прошёл ({exc}), отправляю по одному")
            for offset, text in enumerate(batch):
                response = client.embeddings.create(model=model, input=text)
                vectors[start + offset] = list(response.data[0].embedding)
        start += len(batch)
        print(f"  готово {min(start, len(texts))}/{len(texts)}")
    return vectors


def build_index():
    """Собрать index.json: те же поля, что в corpus.json, плюс embedding."""
    load_dotenv(BASE_DIR / ".env")
    corpus = load_corpus()
    client = make_client()
    model = require_env("EMBEDDING_MODEL")
    doc_prefix = os.environ.get("DOCUMENT_PREFIX", "")
    texts = [doc_prefix + record["text"] for record in corpus]

    print(f"Считаю эмбеддинги: {len(texts)} фрагментов, модель {model}")
    vectors = embed_texts(client, texts, model)

    if any(vector is None for vector in vectors):
        raise SystemExit("Ошибка: для части фрагментов не получен вектор")
    dimensions = {len(vector) for vector in vectors}
    if len(dimensions) != 1 or 0 in dimensions:
        raise SystemExit(f"Ошибка: векторы разной или нулевой размерности: {dimensions}")

    index = [
        {"id": record["id"], "text": record["text"], "source": record["source"], "embedding": vector}
        for record, vector in zip(corpus, vectors)
    ]
    INDEX_PATH.write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
    print(f"Сохранено {INDEX_PATH.name}: {len(index)} записей, размерность вектора {dimensions.pop()}")
    return index


def verify_index():
    """Быстрая самопроверка: число записей совпадает, векторы непустые и одной длины."""
    corpus = load_json(CORPUS_PATH)
    index = load_json(INDEX_PATH)
    print(f"corpus.json: {len(corpus)} записей, index.json: {len(index)} записей")
    if len(corpus) != len(index):
        print("ВНИМАНИЕ: число записей не совпадает — пересоберите индекс")
    dims = {len(record["embedding"]) for record in index}
    print("размерности в index.json:", dims)
    by_id = {record["id"]: record for record in index}
    sample = corpus[0]["id"]
    ok = by_id[sample]["text"] == corpus[0]["text"]
    print(f"фрагмент {sample} в индексе совпадает с корпусом: {ok}")


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    build_index()
    verify_index()
