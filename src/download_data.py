"""Скачать открытые данные о погоде и сохранить их в data/source.csv.

Источник: Open-Meteo Historical Weather API (https://open-meteo.com/),
лицензия CC BY 4.0. Данные бесплатны, ключ не нужен.
Параметры запроса (координаты, даты, набор переменных) зафиксированы ниже.

Запуск:  python src/download_data.py
"""

import csv
import json
import urllib.parse
import urllib.request
from pathlib import Path

# Города и их координаты: (название, широта, долгота)
CITIES = [
    ("Москва", 55.7558, 37.6173),
    ("Санкт-Петербург", 59.9343, 30.3351),
    ("Казань", 55.7887, 49.1221),
    ("Сочи", 43.6028, 39.7346),
]

START_DATE = "2024-01-01"
END_DATE = "2024-12-31"

DAILY_VARS = [
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "wind_speed_10m_max",
    "sunshine_duration",
]

API_URL = "https://archive-api.open-meteo.com/v1/archive"

CSV_COLUMNS = [
    "date",
    "city",
    "temp_max_c",
    "temp_min_c",
    "precipitation_mm",
    "wind_max_kmh",
    "sunshine_hours",
]

OUT_PATH = Path(__file__).resolve().parent.parent / "data" / "source.csv"


def fetch_city(lat, lon):
    """Запросить у Open-Meteo дневные данные за период и вернуть JSON."""
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": START_DATE,
        "end_date": END_DATE,
        "daily": ",".join(DAILY_VARS),
        "timezone": "auto",
        "wind_speed_unit": "kmh",
    }
    url = API_URL + "?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers={"User-Agent": "weather-project/1.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def build_rows():
    """Собрать строки таблицы по всем городам."""
    rows = []
    for city, lat, lon in CITIES:
        payload = fetch_city(lat, lon)
        daily = payload["daily"]
        for i, date in enumerate(daily["time"]):
            sunshine_seconds = daily["sunshine_duration"][i]
            rows.append(
                {
                    "date": date,
                    "city": city,
                    "temp_max_c": daily["temperature_2m_max"][i],
                    "temp_min_c": daily["temperature_2m_min"][i],
                    "precipitation_mm": daily["precipitation_sum"][i],
                    "wind_max_kmh": daily["wind_speed_10m_max"][i],
                    "sunshine_hours": round(sunshine_seconds / 3600, 2),
                }
            )
    return rows


def save_csv(rows, path=OUT_PATH):
    """Записать строки в CSV с заголовком."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    return path


def main():
    rows = build_rows()
    path = save_csv(rows)
    print(f"Сохранено {len(rows)} строк в {path}")


if __name__ == "__main__":
    main()
