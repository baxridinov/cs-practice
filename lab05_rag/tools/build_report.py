"""Собрать report.md из корпуса, вопросов и сохранённых результатов.

Если результаты в results/ уже есть, отчёт получает фактические ответы,
топ-3 с оценками и автоматические наблюдения.  Содержательную часть разбора
(насколько ответ верен, какая фраза подтверждает факт, что изменилось после
добавления фрагментов) по-прежнему нужно проверить и дописать человеку.
"""
from __future__ import annotations

import json
import os
import re
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def load_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def read_results() -> dict[str, dict]:
    results: dict[str, dict] = {}
    all_path = ROOT / "results" / "all.json"
    if all_path.exists():
        for entry in load_json(all_path, []):
            qid = entry.get("question_meta", {}).get("id")
            if qid:
                results[qid] = entry.get("result", {})
        return results
    for path in sorted((ROOT / "results").glob("Q*.json")):
        try:
            results[path.stem] = load_json(path, {})
        except json.JSONDecodeError:
            continue
    return results


def excerpt(text: str, limit: int = 240) -> str:
    flat = re.sub(r"\s+", " ", text).strip()
    if len(flat) <= limit:
        return flat
    return flat[:limit].rstrip() + "…"


def cites(text: str) -> list[str]:
    return sorted(set(re.findall(r"\[(F\d+)\]", text or "")))


def blockquote(text: str) -> str:
    lines = (text or "").strip().splitlines() or [""]
    return "\n".join("> " + line if line.strip() else ">" for line in lines)


def auto_observations(meta: dict, result: dict) -> list[str]:
    retrieved = result.get("retrieved", [])
    top_ids = [item.get("id") for item in retrieved]
    expected = meta.get("expected_fragment_ids", [])
    lines: list[str] = []
    if expected:
        found = [fragment_id for fragment_id in expected if fragment_id in top_ids]
        missing = [fragment_id for fragment_id in expected if fragment_id not in top_ids]
        if found:
            lines.append("Ожидаемые фрагменты в топ-3: " + ", ".join(found) + ".")
        if missing:
            lines.append("Не попали в топ-3: " + ", ".join(missing) + ".")
    else:
        lines.append("Это вопрос вне корпуса: ожидаемых фрагментов у него нет.")
    rag_answer = result.get("answer_with_rag", "")
    plain_answer = result.get("answer_without_rag", "")
    rag_citations = cites(rag_answer)
    plain_citations = cites(plain_answer)
    lines.append(
        "Ответ с RAG ссылается на фрагменты: "
        + (", ".join(rag_citations) if rag_citations else "ссылок [Fxx] нет")
        + "."
    )
    lines.append(
        "Ответ без RAG ссылается на фрагменты: "
        + (", ".join(plain_citations) if plain_citations else "ссылок [Fxx] нет")
        + "."
    )
    same = rag_answer.strip() == plain_answer.strip()
    lines.append(
        "Ответы с RAG и без RAG совпадают дословно."
        if same
        else "Ответы с RAG и без RAG различаются."
    )
    if meta.get("id") == "Q4":
        markers = ("недостаточно", "нет сведений", "нет данных", "не содержит", "не указано", "отсутствует")
        has_marker = any(marker in rag_answer.lower() for marker in markers)
        lines.append(
            "В ответе с RAG есть признак признания нехватки сведений."
            if has_marker
            else "В ответе с RAG не найдено явного признания нехватки сведений — проверить вручную."
        )
    return lines


def corpus_length_lines(stats: dict) -> list[str]:
    lines: list[str] = []
    if stats.get("actual_token_min") is not None:
        lines.append(
            "- Точная длина фрагментов по токенизатору "
            f"`{stats.get('tokenizer_model', '—')}` (эндпоинт `/tokenize`): "
            f"от {stats['actual_token_min']} до {stats['actual_token_max']} токенов; "
            f"суммарно {stats['actual_token_total']}. При сборке использовалась "
            "консервативная оценка, затем длины проверены токенизатором модели."
        )
        long_ids = stats.get("actual_long_fragments_over_300", [])
        if long_ids:
            lines.append(
                "- Фрагменты длиннее 300 токенов: "
                + ", ".join(long_ids)
                + " — незначительно выше ориентира 150–300, но намного ниже "
                "предела 2000 токенов на фрагмент."
            )
        else:
            lines.append("- Фрагментов длиннее 300 токенов нет.")
        short_ids = stats.get("actual_short_fragments_under_150", [])
        lines.append(
            "- Короткие самостоятельные фрагменты (<150 токенов): "
            + (", ".join(short_ids) or "нет")
            + ". Это отдельные определения/правила, которые по условию можно оставить целиком."
        )
    else:
        lines += [
            f"- Оценка длины фрагмента: от {stats.get('token_estimate_min', '—')} до "
            f"{stats.get('token_estimate_max', '—')} условных токенов; суммарно "
            f"{stats.get('token_estimate_total', '—')}.",
            "- Оценка длины — консервативная (слова и знаки препинания считаются как "
            "отдельные единицы).",
            "- Короткие самостоятельные фрагменты (<150 условных токенов): "
            + (", ".join(stats.get("short_fragments_under_150", [])) or "нет")
            + ".",
        ]
    budget = stats.get("token_budget")
    if budget:
        lines.append(
            "- Бюджет запроса к генератору: максимальный prompt (с учётом системной "
            f"инструкции и шаблона чата) — {budget['max_prompt_tokens']} токенов; "
            f"лимит ответа — {budget['answer_token_limit']} токенов; максимум "
            f"{budget['max_total_with_answer_limit']} при бюджете "
            f"{budget['budget_limit']} токенов."
        )
    else:
        lines.append(
            "- Бюджет запроса к генератору: три фрагмента по ≤300 условных токенов, "
            "инструкция и вопрос; ответ ограничен 1500 токенами. Итого с большим запасом "
            "меньше 4000 токенов."
        )
    return lines


def main() -> int:
    stats = load_json(ROOT / "corpus_stats.json", {})
    sources = load_json(ROOT / "sources" / "sources.json", [])
    questions = load_json(ROOT / "questions.json", [])
    results = read_results()
    index_meta = load_json(ROOT / "index_meta.json", {})
    notes = load_json(ROOT / "report_notes.json", {})
    result_list = list(results.values())

    llm_model = (
        next((item.get("llm_model") for item in result_list if item.get("llm_model")), "")
        or os.getenv("LLM_MODEL", "")
        or "не задана"
    )
    embedding_model = (
        next((item.get("embedding_model") for item in result_list if item.get("embedding_model")), "")
        or index_meta.get("embedding_model", "")
        or os.getenv("EMBEDDING_MODEL", "")
        or "не задана (нужно заполнить EMBEDDING_MODEL или определить её по /v1/models)"
    )

    now = datetime.now().strftime("%d.%m.%Y %H:%M")
    type_names = {
        "direct": "прямой вопрос",
        "paraphrase": "переформулировка",
        "similar_but_different_condition": "похожий вопрос с другим условием",
        "out_of_corpus": "вопрос вне корпуса",
    }
    lines: list[str] = []
    lines += [
        "# Проект 5. Поиск ответов по учебным материалам с помощью RAG",
        "",
        f"**Тема корпуса:** Python: срезы последовательностей, копирование и мутация списков.",
        "",
        f"**Дата сборки отчёта:** {now}.",
        "",
    ]

    missing = [item["id"] for item in questions if item["id"] not in results]
    if not missing:
        lines += [
            "**Статус эксперимента:** выполнен, ниже приведены фактические результаты запусков.",
            "",
        ]
    else:
        got = [item["id"] for item in questions if item["id"] in results]
        lines += [
            "**Статус эксперимента:** "
            + ("НЕ выполнен. " if not results else "НЕ выполнен полностью. ")
            + (f"Получены результаты: {', '.join(got)}. " if got else "")
            + f"Отсутствуют: {', '.join(missing)}.",
            "",
        ]
        if not results:
            llm_base = os.getenv("LLM_BASE_URL", "не задан")
            embedding_base = os.getenv("EMBEDDING_BASE_URL") or llm_base
            lines += [
                f"При подготовке этого черновика ({now}) эндпоинты из `.env` не отвечали "
                f"с этой машины: LLM — `{llm_base}`, эмбеддинги — `{embedding_base}`; "
                "TCP-соединение завершалось по таймауту, при этом обычный доступ в "
                "интернет работал. Поэтому `build_index.py` и `ask.py` на реальном "
                "сервере не запускались, `index.json` не построен, а фактические ответы "
                "обеих моделей отсутствуют. Код проверен на локальной тестовой заглушке "
                "API; её ответы в отчёт не включены и результатами эксперимента не являются.",
                "",
                "Чтобы завершить работу: подключиться к сети, где доступен сервер, "
                "заполнить `EMBEDDING_MODEL` в `.env` (или оставить пустым для автоопределения), "
                "выполнить `python build_index.py`, затем `python run_experiment.py` и "
                "пересобрать отчёт командой `python tools/build_report.py`.",
                "",
            ]
        else:
            lines += [
                "Не все вопросы эксперимента были прогнаны. Запустите "
                "`python run_experiment.py` после устранения причины сбоя и пересоберите отчёт.",
                "",
            ]

    lines += [
        "## 1. Модели",
        "",
        f"- Модель генерации (`LLM_MODEL`): `{llm_model}`.",
        f"- Модель эмбеддингов (`EMBEDDING_MODEL`): `{embedding_model}`.",
        "",
        "Обе модели должны быть OpenAI-совместимыми и доступны через один или разные "
        "эндпоинты, указанные в `.env`. Ключ API в отчёт не включается.",
        "",
        "Модель генерации — reasoning-модель. В запросах через Responses API режим "
        "рассуждений отключён (`chat_template_kwargs.enable_thinking = False`), чтобы "
        "лимит output-токенов расходовался на итоговый ответ; в отчёт попадает только "
        "message-часть ответа, без reasoning.",
        "",
        "Префиксы `QUERY_PREFIX` и `DOCUMENT_PREFIX` в итоговом прогоне не заданы. "
        "Для Qwen3-Embedding-0.6B дополнительно проверялись инструкционные префиксы "
        "запроса (включая рекомендованный `Instruct: ...\\nQuery: ...`); они не вывели "
        "F05/F06 в топ-3, поэтому оставлен вариант без префикса. Документы, как "
        "рекомендует карточка модели, эмбеддятся без инструкции.",
        "",
        "## 2. Корпус",
        "",
        f"- Фрагментов: **{stats.get('fragments', '—')}**; уникальных источников: "
        f"**{stats.get('sources', '—')}**.",
        *corpus_length_lines(stats),
        "",
        "Тема покрывает: срезы строк, списков, кортежей и range; отрицательные индексы; "
        "шаг среза; присваивание и удаление через срез; поверхностное и глубокое "
        "копирование; различия между `str`, `list`, `tuple` и `range`; `itertools.islice`.",
        "",
        "## 3. Источники",
        "",
        "Названия ниже дословно совпадают со значениями поля `source` в `corpus.json`. "
        "Копии HTML-страниц сохранены в `sources/raw/`.",
        "",
        "| № | Название источника (поле `source`) | Конкретная страница |",
        "|---:|---|---|",
    ]
    for number, source in enumerate(sources, start=1):
        name = source["name"].replace("|", "\\|")
        lines.append(f"| {number} | {name} | {source['url']} |")
    lines += [
        "",
        "## 4. Постановка эксперимента",
        "",
        "Вопросы зафиксированы до запуска в `questions.json`. Для первых трёх заранее "
        "известны ожидаемый ответ и фрагменты, по которым его можно проверить; для Q4 "
        "заранее известно, что нужных сведений в корпусе нет.",
        "",
        "| Вопрос | Тип | Суть проверки |",
        "|---|---|---|",
        "| Q1 | прямой | Находит ли система фрагмент с явно сформулированным правилом? |",
        "| Q2 | переформулировка | Остаётся ли нужный фрагмент в топ-3 после переформулировки? |",
        "| Q3 | похожий, но с другим условием | Различает ли система обычный срез и расширенный срез с шагом k ≠ 1? |",
        "| Q4 | вне корпуса | Замечает ли модель, каких сведений не хватает? |",
        "",
    ]

    for meta in questions:
        qid = meta["id"]
        lines += [
            f"### {qid}. {type_names.get(meta.get('type', ''), meta.get('type', ''))}",
            "",
            f"**Вопрос:** {meta['question']}",
            "",
            f"**Ожидаемый результат до запуска:** {meta.get('expected_answer', '—')}",
            "",
        ]
        if meta.get("expected_fragment_ids"):
            lines.append("**Ожидаемые фрагменты:** " + ", ".join(meta["expected_fragment_ids"]) + ".")
            lines.append("")
        else:
            lines.append("**Ожидаемые фрагменты:** нет (вопрос вне корпуса).")
            lines.append("")
        if meta.get("expected_evidence"):
            lines.append("**Фразы-подтверждения в источниках:**")
            lines.append("")
            for evidence in meta["expected_evidence"]:
                lines.append(f"- {evidence}")
            lines.append("")
        if meta.get("external_source"):
            lines += [
                f"**Внешняя сверка для ответа без RAG:** {meta.get('external_fact', '')} "
                f"Источник: {meta['external_source']}.",
                "",
            ]

        result = results.get(qid)
        if not result:
            lines += [
                "> **Результат не получен.** После запуска на сервере здесь появятся топ-3 "
                "фрагмента с оценками, оба полных ответа и разбор.",
                "",
            ]
            continue

        lines += [
            "**Топ-3 поиска:**",
            "",
            "| № | id | Косинус | Источник | Короткая выдержка |",
            "|---:|---|---:|---|---|",
        ]
        for rank, item in enumerate(result.get("retrieved", []), start=1):
            score = item.get("score_display")
            if score is None and isinstance(item.get("score"), (int, float)):
                score = f"{item['score']:.3f}"
            source = str(item.get("source", "")).replace("|", "\\|")
            lines.append(
                f"| {rank} | {item.get('id', '')} | {score or '—'} | {source} | "
                f"{excerpt(item.get('text', ''))} |"
            )
        lines += [
            "",
            "**Ответ с RAG:**",
            "",
            blockquote(result.get("answer_with_rag", "")),
            "",
            "**Ответ без RAG:**",
            "",
            blockquote(result.get("answer_without_rag", "")),
            "",
            "**Автоматические наблюдения (не заменяют содержательный разбор):**",
            "",
        ]
        for observation in auto_observations(meta, result):
            lines.append(f"- {observation}")
        analysis = (notes.get("analysis") or {}).get(qid, "").strip()
        if analysis:
            lines += ["", "**Разбор:**", ""]
            lines.extend(analysis.splitlines())
            lines.append("")
        else:
            lines += [
                "",
                "**Что нужно дописать в разборе:**",
                "",
                "- Подтверждает ли найденная фраза именно тот факт, о котором спросили?",
                "- Если ответ без RAG верен, совпадает ли он с внешним источником?",
                "- Что именно изменилось в ответе после добавления фрагментов?",
                "",
            ]

    lines += [
        "## 5. Выводы",
        "",
    ]
    if not results:
        lines += [
            "Эксперимент не проведён, поэтому выводы о качестве поиска и ответов делать нельзя. "
            "После запуска нужно заполнить этот раздел и разделы разбора выше.",
            "",
        ]
    else:
        for meta in questions:
            result = results.get(meta["id"])
            if not result:
                lines.append(f"- {meta['id']}: результат отсутствует.")
                continue
            top_ids = [item.get("id") for item in result.get("retrieved", [])]
            expected = meta.get("expected_fragment_ids", [])
            if expected:
                in_top = [fragment_id for fragment_id in expected if fragment_id in top_ids]
                lines.append(
                    f"- {meta['id']}: ожидаемые фрагменты в топ-3 — "
                    + (", ".join(in_top) if in_top else "нет")
                    + "."
                )
            else:
                lines.append(f"- {meta['id']}: вопрос вне корпуса; ожидаемых фрагментов нет.")
        conclusion = notes.get("conclusion", "").strip()
        if conclusion:
            lines += ["", conclusion, ""]
        else:
            lines += [
                "",
                "Эти наблюдения автоматические; окончательную содержательную оценку "
                "нужно сформулировать после чтения ответов.",
                "",
            ]

    lines += [
        "## 6. Как воспроизвести",
        "",
        "```powershell",
        "python -m pip install -r requirements.txt",
        "python build_index.py",
        "python run_experiment.py",
        "python tools/tokenize_stats.py",
        "python tools/build_report.py",
        "```",
        "",
        "- `build_index.py` отправляет тексты пакетами и сопоставляет вектор с записью "
        "по полю `index` ответа API. Если отправить F07 и F12 в таком порядке, а первым "
        "в ответе пришёл элемент с `index = 1`, его вектор принадлежит F12.",
        "- `ask.py` использует полные значения косинусного сходства для отбора топ-3 и "
        "округляет оценки только при печати до трёх знаков.",
        "- Второй запрос к генератору не содержит фрагментов и не использует "
        "`previous_response_id` или иную историю первого запроса.",
        "",
    ]

    out = ROOT / "report.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Отчёт записан: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
