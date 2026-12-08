"""Небольшой блок с NumPy по тем же данным из CSV.

Массивы собираются из data/source.csv, а не пишутся вручную.
Запуск:  python src/numpy_block.py
"""

import numpy as np

from load_data import read_rows


def load_arrays():
    """Вернуть массивы: суточная температура и таблицу из двух столбцов."""
    rows = read_rows()

    # 1) Один числовой столбец — максимальная температура за день.
    temperatures = np.array([row["temp_max_c"] for row in rows], dtype=float)

    # 2) Таблица из двух числовых столбцов: температура и осадки.
    table = np.array(
        [[row["temp_max_c"], row["precipitation_mm"]] for row in rows],
        dtype=float,
    )
    return temperatures, table


def main():
    values, table = load_arrays()

    print("=== Один числовой столбец: temp_max_c ===")
    print("values.shape =", values.shape)
    print("values.mean() =", round(values.mean(), 3))
    print("values.max()  =", values.max())
    print("values.min()  =", values.min())
    print("values.std()  =", round(values.std(), 3))

    # Булева маска: значения выше среднего.
    above_average = values[values > values.mean()]
    print("len(values[values > mean]) =", len(above_average))
    print(
        "доля значений выше среднего: "
        f"{len(above_average) / len(values):.1%}"
    )

    print()
    print("=== Таблица NumPy из двух столбцов (temp_max_c, precipitation_mm) ===")
    print("table.shape =", table.shape)
    print("table[:3, :2] =")
    print(table[:3, :2])
    print()
    print("среднее по столбцам =", np.round(table.mean(axis=0), 3))
    print("максимум по столбцам =", table.max(axis=0))

    # Ещё один маленький пример с маской: дни, когда шёл дождь.
    rainy = table[table[:, 1] >= 1.0]
    print(
        f"дней с осадками ≥ 1 мм: {len(rainy)} "
        f"({len(rainy) / len(table):.1%} строк)"
    )
    print(
        "средняя температура в дождливые дни: ",
        round(rainy[:, 0].mean(), 2),
    )


if __name__ == "__main__":
    main()
