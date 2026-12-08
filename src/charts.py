"""Четыре графика Matplotlib по данным из data/source.csv.

1. линия       — средняя температура по месяцам (по городам);
2. столбцы      — сумма осадков по городам за год;
3. гистограмма  — распределение суточной температуры;
4. точки        — солнечные часы и температура.

Картинки сохраняются в папку charts/.
Запуск:  python src/charts.py
"""

import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # чтобы графики сохранялись без окна
import matplotlib.pyplot as plt
import numpy as np

from analysis import daily_mean, MONTH_NAMES
from load_data import read_rows

CHARTS_DIR = Path(__file__).resolve().parent.parent / "charts"
MONTHS = [MONTH_NAMES[i] for i in range(1, 13)]
MONTHS_SHORT = [m[:3] for m in MONTHS]
COLORS = {
    "Москва": "#1f77b4",
    "Санкт-Петербург": "#2ca02c",
    "Казань": "#ff7f0e",
    "Сочи": "#d62728",
}


def monthly_by_city(rows):
    """Средняя суточная температура по месяцам для каждого города."""
    result = {}
    for city in COLORS:
        part = [row for row in rows if row["city"] == city]
        result[city] = []
        for month in range(1, 13):
            month_rows = [row for row in part if row["date"].month == month]
            result[city].append(
                sum(daily_mean(row) for row in month_rows) / len(month_rows)
            )
    return result


def precipitation_by_city(rows):
    """Сумма осадков за год по каждому городу."""
    totals = {city: 0.0 for city in COLORS}
    for row in rows:
        totals[row["city"]] += row["precipitation_mm"]
    return totals


def chart_monthly_line(rows, monthly):
    """График 1: линия — температура по месяцам для каждого города."""
    fig, ax = plt.subplots(figsize=(9, 5.5))
    for city, values in monthly.items():
        ax.plot(
            MONTHS_SHORT,
            values,
            marker="o",
            linewidth=2,
            label=city,
            color=COLORS[city],
        )
    ax.axhline(0, color="gray", linewidth=0.8, linestyle="--")
    ax.set_title("Средняя температура по месяцам, 2024 год", fontsize=13)
    ax.set_xlabel("Месяц")
    ax.set_ylabel("Температура, °C")
    ax.grid(alpha=0.3)
    ax.legend(title="Город")
    fig.tight_layout()
    path = CHARTS_DIR / "01_temperature_by_month.png"
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return path


def chart_precipitation_bar(totals):
    """График 2: столбцы — годовая сумма осадков по городам."""
    cities = list(totals.keys())
    values = [totals[city] for city in cities]

    fig, ax = plt.subplots(figsize=(9, 5.5))
    bars = ax.bar(cities, values, color=[COLORS[c] for c in cities])
    # Числовая ось начинается с нуля.
    ax.set_ylim(0, max(values) * 1.15)
    ax.set_title("Сумма осадков по городам за 2024 год", fontsize=13)
    ax.set_xlabel("Город")
    ax.set_ylabel("Осадки, мм")
    ax.grid(axis="y", alpha=0.3)
    ax.bar_label(bars, fmt="%.0f мм", padding=4)
    fig.tight_layout()
    path = CHARTS_DIR / "02_precipitation_by_city.png"
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return path


def chart_temperature_hist(rows):
    """График 3: гистограмма распределения суточной температуры."""
    values = np.array([daily_mean(row) for row in rows], dtype=float)

    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.hist(values, bins=30, color="#4c72b0", edgecolor="white")
    ax.axvline(values.mean(), color="#d62728", linestyle="--", linewidth=2)
    ax.text(
        values.mean() + 1.5,
        ax.get_ylim()[1] * 0.72,
        f"среднее = {values.mean():.1f} °C",
        color="#d62728",
        bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.8},
    )
    ax.set_title("Распределение суточной температуры, все города", fontsize=13)
    ax.set_xlabel("Температура, °C")
    ax.set_ylabel("Количество наблюдений")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    path = CHARTS_DIR / "03_temperature_histogram.png"
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return path


def chart_sunshine_scatter(rows):
    """График 4: точки — солнечные часы и температура."""
    fig, ax = plt.subplots(figsize=(9, 5.5))
    for city, color in COLORS.items():
        part = [row for row in rows if row["city"] == city]
        sun = [row["sunshine_hours"] for row in part]
        temp = [daily_mean(row) for row in part]
        ax.scatter(sun, temp, s=14, alpha=0.5, label=city, color=color)
    ax.set_title("Солнечные часы и температура в течение дня", fontsize=13)
    ax.set_xlabel("Солнечных часов за сутки")
    ax.set_ylabel("Средняя температура, °C")
    ax.grid(alpha=0.3)
    ax.legend(title="Город")
    fig.tight_layout()
    path = CHARTS_DIR / "04_sunshine_vs_temperature.png"
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return path


def main():
    os.makedirs(CHARTS_DIR, exist_ok=True)
    rows = read_rows()
    monthly = monthly_by_city(rows)
    totals = precipitation_by_city(rows)

    paths = [
        chart_monthly_line(rows, monthly),
        chart_precipitation_bar(totals),
        chart_temperature_hist(rows),
        chart_sunshine_scatter(rows),
    ]
    for path in paths:
        print(f"сохранено: {path}")


if __name__ == "__main__":
    main()
