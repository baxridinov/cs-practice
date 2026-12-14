"""Поиск по индексу и сравнение ответов модели с RAG и без RAG.

Запуск:
    python ask.py                       — спросит вопрос в консоли
    python ask.py "вопрос"              — вопрос аргументом
    python ask.py "вопрос" --save out.json
"""

import argparse
import json
import os
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from openai import OpenAI

import build_index

BASE_DIR = Path(__file__).resolve().parent
INDEX_PATH = BASE_DIR / "index.json"

INSTRUCTION = (
    "Ты — учебный помощник по стандартной библиотеке Python. Отвечай на русском языке, "
    "кратко и по делу. Если в сообщении приведены фрагменты документации, опирайся только "
    "на них: ссылайся на идентификаторы фрагментов в квадратных скобках (например, [F35]) "
    "и обосновывай ответ. Если в приведённых фрагментах нет нужных сведений, прямо скажи, "
    "каких данных не хватает, и не выдумывай. Если фрагменты не приведены, ответь на вопрос "
    "по своим знаниям и отметь, что ответ основан не на предоставленных материалах."
)


def resolve_env(name):
    """Значение переменной окружения; понятная ошибка, если её нет."""
    value = os.environ.get(name, "").strip()
    if not value:
        raise SystemExit(f"Ошибка: в .env не задана переменная {name}")
    return value


def cosine_similarity(a, b):
    """Косинусное сходство двух векторов (полная точность)."""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    denominator = np.linalg.norm(a) * np.linalg.norm(b)
    if denominator == 0:
        return 0.0
    return float(a @ b / denominator)


def load_index():
    """Прочитать index.json; если его нет — построить (первый запуск)."""
    if not INDEX_PATH.exists():
        print("index.json не найден — строю индекс при первом запуске...")
        build_index.build_index()
    return json.loads(INDEX_PATH.read_text(encoding="utf-8"))


def embed_question(client, question):
    """Вектор вопроса той же моделью; при необходимости с QUERY_PREFIX."""
    prefix = os.environ.get("QUERY_PREFIX", "")
    response = client.embeddings.create(
        model=resolve_env("EMBEDDING_MODEL"),
        input=prefix + question,
    )
    return list(response.data[0].embedding)


def search(index, question_vector, top_k=3):
    """Топ-k фрагментов по косинусному сходству (отбор по полным значениям)."""
    scored = [
        (cosine_similarity(question_vector, record["embedding"]), record)
        for record in index
    ]
    scored.sort(key=lambda item: item[0], reverse=True)
    return scored[:top_k]


def build_rag_prompt(question, hits):
    """Запрос к модели: инструкция + три фрагмента с id + вопрос."""
    fragments = "\n\n".join(f"[{record['id']}] {record['text']}" for _, record in hits)
    return (
        f"{INSTRUCTION}\n\n"
        f"Фрагменты документации:\n\n{fragments}\n\n"
        f"Вопрос: {question}"
    )


def build_plain_prompt(question):
    """Запрос без фрагментов: та же инструкция и тот же вопрос."""
    return f"{INSTRUCTION}\n\nВопрос: {question}"


def call_model(client, prompt, max_output_tokens=700):
    """Один независимый вызов модели через Responses API."""
    model = resolve_env("LLM_MODEL")
    kwargs = {"model": model, "input": prompt, "max_output_tokens": max_output_tokens}
    try:
        response = client.responses.create(**kwargs)
    except Exception as exc:  # noqa: BLE001
        if "max_output_tokens" not in str(exc):
            raise
        kwargs.pop("max_output_tokens")
        response = client.responses.create(**kwargs)

    text = getattr(response, "output_text", None)
    if not text:
        parts = []
        for item in getattr(response, "output", None) or []:
            for block in getattr(item, "content", None) or []:
                block_text = getattr(block, "text", None)
                if block_text:
                    parts.append(block_text)
        text = "\n".join(parts)
    return (text or "").strip()


def main():
    parser = argparse.ArgumentParser(description="RAG-поиск по учебному корпусу")
    parser.add_argument("question", nargs="?", default=None, help="вопрос; иначе спросим в консоли")
    parser.add_argument("--top-k", type=int, default=3, help="сколько фрагментов найти")
    parser.add_argument("--save", default=None, help="куда сохранить результат в JSON")
    args = parser.parse_args()

    load_dotenv(BASE_DIR / ".env")
    index = load_index()
    client = build_index.make_client()

    question = args.question if args.question else input("Введите вопрос: ").strip()
    if not question:
        raise SystemExit("Ошибка: пустой вопрос")

    question_vector = embed_question(client, question)
    hits = search(index, question_vector, args.top_k)

    print(f"\nВопрос: {question}")
    print("\n=== ТОП-3 ФРАГМЕНТА (оценки округлены до 3 знаков) ===")
    for rank, (score, record) in enumerate(hits, start=1):
        print(f"\n{rank}. [{record['id']}] сходство = {score:.3f}")
        print(f"   источник: {record['source']}")
        print(f"   текст: {record['text']}")

    rag_prompt = build_rag_prompt(question, hits)
    plain_prompt = build_plain_prompt(question)

    print("\n=== ЗАПРОС С RAG (текст перед отправкой) ===")
    print(rag_prompt)
    print("\n=== ЗАПРОС БЕЗ RAG (текст перед отправкой) ===")
    print(plain_prompt)

    print("\nОтправляю два независимых запроса к модели...")
    answer_rag = call_model(client, rag_prompt)
    answer_plain = call_model(client, plain_prompt)

    print("\n=== ОТВЕТ С RAG ===")
    print(answer_rag)
    print("\n=== ОТВЕТ БЕЗ RAG ===")
    print(answer_plain)

    if args.save:
        result = {
            "question": question,
            "top_k": args.top_k,
            "hits": [
                {
                    "id": record["id"],
                    "score": score,
                    "source": record["source"],
                    "text": record["text"],
                }
                for score, record in hits
            ],
            "prompt_rag": rag_prompt,
            "prompt_plain": plain_prompt,
            "answer_rag": answer_rag,
            "answer_plain": answer_plain,
        }
        save_path = Path(args.save)
        save_path.parent.mkdir(parents=True, exist_ok=True)
        save_path.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"\nРезультат сохранён: {save_path}")


if __name__ == "__main__":
    main()
