"""Чтение CSV-файла с погодой.

Модуль ничего не считает: он только читает файл и приводит строки
к удобному виду (числа становятся float, дата — datetime.date).
Другие скрипты проекта импортируют функцию read_rows().
"""

import csv
from datetime import date
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "data" / "source.csv"

# Какие поля CSV являются числами
NUMERIC_FIELDS = (
    "temp_max_c",
    "temp_min_c",
    "precipitation_mm",
    "wind_max_kmh",
    "sunshine_hours",
)


def parse_row(raw):
    """Преобразовать одну строку CSV (словарь строк) в словарь с числами."""
    row = {
        "date": date.fromisoformat(raw["date"]),
        "city": raw["city"],
    }
    for field in NUMERIC_FIELDS:
        value = raw[field].strip()
        row[field] = float(value) if value else None
    return row


def read_rows(path=None):
    """Прочитать CSV и вернуть список словарей."""
    path = Path(path) if path else DEFAULT_PATH
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return [parse_row(raw) for raw in reader]


def main():
    rows = read_rows()
    cities = sorted({row["city"] for row in rows})
    first = rows[0]
    last = rows[-1]
    print(f"Файл: {DEFAULT_PATH.name}")
    print(f"Строк прочитано: {len(rows)}")
    print(f"Города ({len(cities)}): {', '.join(cities)}")
    print(f"Период: {first['date']} — {last['date']}")
    print(f"Колонки: {', '.join(first.keys())}")


if __name__ == "__main__":
    main()
