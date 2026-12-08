"""Макет дашборда для Yandex DataLens.

Скрипт рисует картинку dashboard.png: так дашборд будет выглядеть после
сборки в DataLens. Сама сборка выполняется в браузере (см. DATALENS_GUIDE.md),
потому что DataLens требует входа в аккаунт.

Запуск:  python dashboard/make_mockup.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from analysis import (
    MONTH_NAMES,
    daily_mean,
    monthly_mean_temperature,
    precipitation_by_city,
    temperature_by_city,
)
from load_data import read_rows

OUT = ROOT / "dashboard" / "dashboard.png"

BG = "#eef1f6"
CARD = "#ffffff"
INK = "#1b1f27"
MUTED = "#6b7280"
ACCENT = ["#1f77b4", "#2ca02c", "#ff7f0e", "#d62728"]


def card(fig, rect):
    """Белая карточка под график."""
    ax = fig.add_axes(rect)
    ax.set_facecolor(CARD)
    for spine in ax.spines.values():
        spine.set_color("#d7dbe3")
    return ax


def main():
    rows = read_rows()
    temp_by_city = temperature_by_city(rows)
    precip_by_city = precipitation_by_city(rows)
    monthly = monthly_mean_temperature(rows)

    fig = plt.figure(figsize=(16, 10), dpi=110)
    fig.patch.set_facecolor(BG)

    # ---- заголовок ----
    fig.text(
        0.03, 0.955,
        "Погода в четырёх городах России, 2024",
        fontsize=22, weight="bold", color=INK,
    )
    fig.text(
        0.03, 0.918,
        "Как различаются температура и осадки по месяцам и между городами?  "
        "Данные: Open-Meteo, 1 464 наблюдения",
        fontsize=12, color=MUTED,
    )
    fig.text(
        0.965, 0.955, "Yandex DataLens",
        fontsize=13, weight="bold", color="#8b5cf6", ha="right",
    )

    # ---- строка фильтров и KPI ----
    fig.patches.append(
        plt.Rectangle((0.03, 0.845), 0.94, 0.055, transform=fig.transFigure,
                      facecolor=CARD, edgecolor="#d7dbe3", zorder=0)
    )
    for i, (label, value) in enumerate(
        [("Город", "Все"), ("Месяц", "Все")]
    ):
        x = 0.045 + i * 0.16
        fig.patches.append(
            plt.Rectangle((x, 0.856), 0.135, 0.033, transform=fig.transFigure,
                          facecolor="#f3f5f9", edgecolor="#c9cfda", zorder=1)
        )
        fig.text(x + 0.006, 0.881, label, fontsize=9, color=MUTED)
        fig.text(x + 0.006, 0.862, value, fontsize=11, color=INK, weight="bold")

    fig.text(
        0.52, 0.868,
        f"Средняя t за год: {np.mean([daily_mean(r) for r in rows]):.1f} °C   |   "
        f"тёплый месяц: июль (+21,6 °C)   |   самый влажный город: Сочи",
        fontsize=10.5, color=INK,
    )

    # ---- линейный график по времени ----
    ax = card(fig, [0.03, 0.475, 0.60, 0.325])
    ax.set_xticks([])
    months = [MONTH_NAMES[m] for m in monthly]
    ax.plot(
        months, [monthly[m] for m in monthly],
        marker="o", linewidth=2.5, color=ACCENT[0],
    )
    ax.fill_between(months, [monthly[m] for m in monthly], color=ACCENT[0], alpha=0.12)
    ax.set_title("Средняя температура по месяцам, °C", fontsize=13, color=INK,
                 loc="left", pad=10)
    ax.set_yticks(np.arange(-10, 26, 5))
    ax.set_xticks(range(len(months)))
    ax.set_xticklabels([m[:3] for m in months])
    ax.tick_params(axis="x", labelsize=9, colors=MUTED)
    ax.tick_params(axis="y", labelsize=9, colors=MUTED)
    ax.grid(axis="y", color="#e5e8ee")
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)

    # ---- круговая диаграмма ----
    ax = card(fig, [0.66, 0.475, 0.31, 0.325])
    ax.set_title("Доля осадков по городам", fontsize=13, color=INK, loc="left", pad=10)
    cities = list(precip_by_city)
    ax.pie(
        [precip_by_city[c] for c in cities],
        labels=[f"{c}\n{precip_by_city[c]:.0f} мм" for c in cities],
        colors=ACCENT, autopct="%1.1f%%", startangle=90,
        textprops={"fontsize": 8.5, "color": INK},
        wedgeprops={"edgecolor": "white", "linewidth": 1.5},
        pctdistance=0.75,
    )

    # ---- столбчатая диаграмма по категориям ----
    ax = card(fig, [0.03, 0.075, 0.40, 0.325])
    ax.set_title("Сумма осадков по городам, мм", fontsize=13, color=INK,
                 loc="left", pad=10)
    bars = ax.bar(cities, [precip_by_city[c] for c in cities], color=ACCENT)
    ax.set_ylim(0, max(precip_by_city.values()) * 1.18)
    ax.bar_label(bars, fmt="%.0f", fontsize=9, color=MUTED, padding=3)
    ax.tick_params(labelsize=9, colors=MUTED)
    ax.grid(axis="y", color="#e5e8ee")
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)

    # ---- таблица ----
    ax = card(fig, [0.45, 0.075, 0.52, 0.325])
    ax.set_title("Основные значения по городам", fontsize=13, color=INK,
                 loc="left", pad=10)
    ax.axis("off")
    cell_text, cell_colors = [], []
    for city in cities:
        part = [r for r in rows if r["city"] == city]
        rainy = sum(1 for r in part if r["precipitation_mm"] >= 1.0)
        cell_text.append([
            city,
            f"{temp_by_city[city]:.1f}",
            f"{precip_by_city[city]:.0f}",
            f"{rainy}",
            f"{np.mean([r['sunshine_hours'] for r in part]):.1f}",
        ])
        cell_colors.append(["#ffffff"] * 5)
    table = ax.table(
        cellText=cell_text,
        colLabels=["Город", "Средняя t, °C", "Осадки, мм", "Дней с дождём",
                   "Солнце, ч/день"],
        cellLoc="center", colLoc="center", loc="center", bbox=[0.02, 0.15, 0.96, 0.72],
    )
    table.auto_set_font_size(False)
    table.set_fontsize(10)
    for (row, col), cell in table.get_celld().items():
        cell.set_edgecolor("#e3e7ee")
        if row == 0:
            cell.set_facecolor("#f3f5f9")
            cell.set_text_props(weight="bold", color=INK)
        else:
            cell.set_text_props(color=INK)

    # ---- подпись ----
    fig.text(
        0.03, 0.018,
        "Макет дашборда. Публичная ссылка на настоящий дашборд — в файле dashboard/LINK.txt",
        fontsize=9.5, color=MUTED,
    )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=110, facecolor=BG)
    plt.close(fig)
    print(f"сохранено: {OUT}")


if __name__ == "__main__":
    main()


