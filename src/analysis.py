"""Расчёты по CSV с погодой.

Здесь несколько небольших функций: каждая считает только одну вещь.
Результаты печатаются в консоль и записываются в results/answers.txt.

Запуск:  python src/analysis.py
"""

from collections import defaultdict
from pathlib import Path

from load_data import read_rows

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
ANSWERS_PATH = RESULTS_DIR / "answers.txt"

CITY_A = "Москва"
CITY_B = "Сочи"


# ---------- маленькие функции для отдельных вопросов ----------


def daily_mean(row):
    """Средняя температура за сутки: середина между максимумом и минимумом."""
    return (row["temp_max_c"] + row["temp_min_c"]) / 2


def count_rows(rows):
    """Сколько строк прочитано из файла."""
    return len(rows)


def mean_temperature(rows):
    """Средняя суточная температура за весь период по всем городам."""
    values = [daily_mean(row) for row in rows]
    return sum(values) / len(values)


def total_precipitation(rows):
    """Сумма осадков по всем строкам, мм."""
    return sum(row["precipitation_mm"] for row in rows)


def precipitation_by_city(rows):
    """Сумма осадков по каждому городу: словарь город -> мм."""
    totals = defaultdict(float)
    for row in rows:
        totals[row["city"]] += row["precipitation_mm"]
    return dict(totals)


def temperature_by_city(rows):
    """Средняя температура по каждому городу: словарь город -> °C."""
    sums, counts = defaultdict(float), defaultdict(int)
    for row in rows:
        sums[row["city"]] += daily_mean(row)
        counts[row["city"]] += 1
    return {city: sums[city] / counts[city] for city in sums}


def top_category(totals):
    """Категория (город) с самым большим значением и само значение."""
    city = max(totals, key=totals.get)
    return city, totals[city]


def monthly_mean_temperature(rows):
    """Средняя температура по месяцам: словарь номер месяца -> °C."""
    sums, counts = defaultdict(float), defaultdict(int)
    for row in rows:
        month = row["date"].month
        sums[month] += daily_mean(row)
        counts[month] += 1
    return {month: sums[month] / counts[month] for month in sorted(sums)}


def monthly_precipitation(rows):
    """Среднемесячные осадки: словарь номер месяца -> мм за день (среднее)."""
    sums, counts = defaultdict(float), defaultdict(int)
    for row in rows:
        month = row["date"].month
        sums[month] += row["precipitation_mm"]
        counts[month] += 1
    return {month: sums[month] / counts[month] for month in sorted(sums)}


def compare_cities(rows, city_a, city_b):
    """Сравнить два города: средняя температура и сумма осадков."""
    result = {}
    for city in (city_a, city_b):
        part = [row for row in rows if row["city"] == city]
        result[city] = {
            "rows": len(part),
            "mean_temp": sum(daily_mean(row) for row in part) / len(part),
            "precipitation": sum(row["precipitation_mm"] for row in part),
            "rainy_days": sum(1 for row in part if row["precipitation_mm"] >= 1.0),
        }
    return result


def mean_daily_amplitude(rows):
    """Своё число: средний суточный размах температуры, °C.

    В CSV отдельного столбца с размахом нет, поэтому считаем формулу
    temp_max_c - temp_min_c для каждой строки и берём среднее.
    """
    amplitudes = [row["temp_max_c"] - row["temp_min_c"] for row in rows]
    return sum(amplitudes) / len(amplitudes)


def rainy_days(rows):
    """Своё число: сколько строк (дней) с осадками не меньше 1 мм."""
    return sum(1 for row in rows if row["precipitation_mm"] >= 1.0)


# ---------- форматирование и запись ответов ----------

MONTH_NAMES = {
    1: "январь", 2: "февраль", 3: "март", 4: "апрель",
    5: "май", 6: "июнь", 7: "июль", 8: "август",
    9: "сентябрь", 10: "октябрь", 11: "ноябрь", 12: "декабрь",
}


def fmt(value, digits=1):
    """Число с пробелом между тысячами и запятой в дробной части."""
    text = f"{value:,.{digits}f}".replace(",", " ")
    return text.replace(".", ",")


def build_answers(rows):
    """Собрать текст answers.txt из результатов функций."""
    by_city_precip = precipitation_by_city(rows)
    by_city_temp = temperature_by_city(rows)
    wettest_city, wettest_value = top_category(by_city_precip)
    warmest_city, warmest_value = top_category(by_city_temp)
    monthly = monthly_mean_temperature(rows)
    monthly_precip = monthly_precipitation(rows)
    comparison = compare_cities(rows, CITY_A, CITY_B)
    warmest_month = max(monthly, key=monthly.get)
    wettest_month = max(monthly_precip, key=monthly_precip.get)

    lines = []
    lines.append(f"Строк в файле: {count_rows(rows)}")
    lines.append(
        f"Средняя суточная температура за год: {fmt(mean_temperature(rows))} °C"
    )
    lines.append(
        f"Сумма осадков за год по всем городам: {fmt(total_precipitation(rows))} мм"
    )
    lines.append(
        f"Самый дождливый город: {wettest_city} ({fmt(wettest_value)} мм за год)"
    )
    lines.append(
        f"Самый тёплый город: {warmest_city} (средняя {fmt(warmest_value)} °C)"
    )
    lines.append("")
    lines.append("Средняя температура по месяцам, °C:")
    for month in monthly:
        lines.append(f"  {MONTH_NAMES[month]:<10} {fmt(monthly[month])}")
    lines.append("")
    lines.append(
        f"Тёплый месяц: {MONTH_NAMES[warmest_month]} "
        f"({fmt(monthly[warmest_month])} °C)"
    )
    lines.append(
        f"Самый влажный месяц (по средним осадкам): {MONTH_NAMES[wettest_month]} "
        f"({fmt(monthly_precip[wettest_month])} мм в день)"
    )
    lines.append("")
    lines.append(f"Сравнение городов {CITY_A} и {CITY_B}:")
    for city in (CITY_A, CITY_B):
        data = comparison[city]
        lines.append(
            f"  {city:<16} средняя t = {fmt(data['mean_temp'])} °C, "
            f"осадки = {fmt(data['precipitation'])} мм, "
            f"дней с осадками = {data['rainy_days']}"
        )
    lines.append("")
    lines.append(
        f"Средний суточный размах температуры: {fmt(mean_daily_amplitude(rows))} °C"
    )
    lines.append(f"Строк (дней) с осадками ≥ 1 мм: {rainy_days(rows)}")
    return "\n".join(lines) + "\n"


def write_answers(text, path=ANSWERS_PATH):
    """Записать готовый текст в файл results/answers.txt."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def main():
    rows = read_rows()
    text = build_answers(rows)
    print(text)
    path = write_answers(text)
    print(f"Ответы сохранены в {path}")


if __name__ == "__main__":
    main()

