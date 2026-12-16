# Проект 5. Поиск ответов по учебным материалам с помощью RAG

Тема корпуса: **Python: срезы последовательностей, копирование и мутация списков**.

## Состав

| Файл / папка | Назначение |
|---|---|
| `corpus.json` | 60 фрагментов (id, text, source) из документации Python и Real Python. |
| `build_index.py` | Читает `corpus.json`, получает эмбеддинги и пишет `index.json`. |
| `ask.py` | Эмбеддит вопрос, выбирает топ-3 по косинусному сходству, печатает запросы и два ответа: с RAG и без RAG. |
| `index.json` | Готовый индекс: 60 векторов размерности 1024. |
| `index_meta.json` | Служебные сведения о модели эмбеддингов и префиксах; создаётся `build_index.py`. |
| `questions.json` | Четыре вопроса эксперимента с ожидаемыми ответами и фрагментами. |
| `run_experiment.py` | Запускает `ask.py` для четырёх вопросов и сохраняет результаты в `results/`. |
| `report.md` | Итоговый отчёт с фактическими ответами и разбором. |
| `report_notes.json` | Текст разбора и выводов, который подставляет `tools/build_report.py`. |
| `results/` | Сохранённые результаты четырёх вопросов (`Q1.json` … `Q4.json`, `all.json`). |
| `sources/SOURCES.md` | Конкретные страницы-источники и соответствие названиям в поле `source`. |
| `sources/raw/` | Локальные копии HTML-страниц источников. |
| `tools/` | Скачивание источников, сборка корпуса, проверка токенизатором, сборка отчёта. |
| `tests/mock_server.py` | Тестовая заглушка OpenAI-совместимого API (не для отчёта). |

## Установка зависимостей

```powershell
python -m pip install numpy openai python-dotenv
```

Или:

```powershell
python -m pip install -r requirements.txt
```

## Настройка `.env`

Создайте `.env` с выданными преподавателем значениями (пример — `.env.example`):

```dotenv
LLM_API_KEY=...
LLM_BASE_URL=http://<LLM_SERVER>:8000/v1
LLM_MODEL=cyankiwi/Qwen3.8-27B-AWQ-INT4
EMBEDDING_BASE_URL=http://<EMBEDDING_SERVER>:8001/v1
EMBEDDING_MODEL=Qwen/Qwen3-Embedding-0.6B
LLM_MAX_OUTPUT_TOKENS=1500
```

Модель `Qwen3.8` — reasoning-модель. В `ask.py` режим рассуждений отключается
через `chat_template_kwargs.enable_thinking = False`, чтобы лимит output-токенов
расходовался на итоговый ответ. В отчёт попадает только message-часть ответа.

Если адрес или имя модели эмбеддингов изменится, их можно посмотреть так:

```powershell
curl.exe -H "Authorization: Bearer <ключ>" http://<EMBEDDING_SERVER>:8001/v1/models
```

Если `EMBEDDING_MODEL` оставить пустым, `build_index.py` и `ask.py` попробуют найти
единственную модель с `embed`/`bge`/`e5`/`gte` в имени через `/v1/models`. Если таких
моделей несколько или нет, скрипт выведет список и попросит указать модель вручную.

Префиксы `QUERY_PREFIX` и `DOCUMENT_PREFIX` необязательны. Если они заданы, пробел
в конце значения значим, например:

```dotenv
QUERY_PREFIX="query: "
DOCUMENT_PREFIX="passage: "
```

## Запуск

```powershell
python build_index.py
python ask.py "Можно ли присваиванием обычному срезу списка изменить длину списка?"
```

После изменения `corpus.json`, `EMBEDDING_MODEL` или `DOCUMENT_PREFIX` индекс
нужно пересобрать заново. `QUERY_PREFIX` влияет только на вектор вопроса и не
требует пересборки документальных векторов.

Вопрос можно ввести и без аргумента:

```powershell
python ask.py
```

`ask.py` печатает:

1. три найденных фрагмента с id, оценкой косинусного сходства, источником и текстом;
2. оба текста запроса до отправки (с фрагментами и без них);
3. ответ модели с метками «С RAG» и «Без RAG».

Второй запрос не содержит ни фрагментов, ни истории первого запроса: это отдельный
вызов Responses API без `previous_response_id`.

## Эксперимент из четырёх вопросов

```powershell
python run_experiment.py
```

Результаты появятся в `results/Q1.json` … `results/Q4.json`, а затем соберутся
в `results/all.json`. После этого проверьте длины точным токенизатором и
пересоберите отчёт:

```powershell
python tools/tokenize_stats.py
python tools/build_report.py
```

`tokenize_stats.py` обращается к `/tokenize` сервера Qwen3.8 и дописывает в
`corpus_stats.json` точные длины фрагментов и бюджета. `build_report.py`
подставляет в `report.md` топ-3 с оценками, оба ответа, автоматические наблюдения
и текст разбора из `report_notes.json`. При изменении результатов разбор в
`report_notes.json` нужно обновить.

## Проверка без стенда

Стенды `http://<LLM_SERVER>:8000/v1` и `http://<EMBEDDING_SERVER>:8001/v1` могут быть
недоступны вне учебной сети.
Для проверки клиентского кода без него есть заглушка:

```powershell
python tests/mock_server.py 8765
```

В другом окне:

```powershell
$env:LLM_BASE_URL = "http://127.0.0.1:8765/v1"
$env:LLM_API_KEY = "mock-key"
$env:LLM_MODEL = "mock-chat-model"
$env:EMBEDDING_MODEL = "mock-embed-model"
python build_index.py
python ask.py "Проверочный вопрос"
```

Заглушка создаёт `index.json` с фиктивными векторами. Перед настоящим запуском
удалите такой `index.json` и пересоберите индекс на реальном сервере.
