# Погода в четырёх городах России, 2024

Итоговый проект по дисциплине «Python: анализ данных»: CSV → Python → NumPy →
Matplotlib → дашборд Yandex DataLens.

- **Автор:** Бахридинов Давлатбек, группа ММ-3
- **Репозиторий:** <https://github.com/baxridinov/cs-practice> (папка `final-project/`)
- **Данные:** `data/source.csv` — открытый архив Open-Meteo, 1 464 строки
- **Дашборд:** [dashboard/LINK.txt](dashboard/LINK.txt) — публичная ссылка на Yandex DataLens
- **Готовые результаты:** `results/answers.txt`, графики в `charts/`, отчёт `report.md`

## Исследовательский вопрос

> **Как различаются температура и осадки по месяцам и между городами
> (Москва, Санкт-Петербург, Казань, Сочи) в 2024 году?**

Вопрос не про «посмотреть данные о погоде», а про конкретное сравнение:
месяц × город × температура/осадки.

## Данные

`data/source.csv` — ежедневная погода за 2024 год для четырёх городов России.

| Колонка | Что это |
|---|---|
| `date` | дата (2024-01-01 … 2024-12-31) |
| `city` | город — **категория** |
| `temp_max_c` / `temp_min_c` | максимум и минимум температуры за сутки, °C |
| `precipitation_mm` | сумма осадков за сутки, мм |
| `wind_max_kmh` | максимальная скорость ветра, км/ч |
| `sunshine_hours` | продолжительность солнечного сияния, часы |

- Всего строк: **1 464** (366 дней × 4 города) — требование «не меньше 100» выполнено.
- Есть категория (`city`), числа (`temp_*`, `precipitation_mm`, …) и дата (`date`).
- Источник, лицензия (CC BY 4.0) и координаты городов: [data/SOURCE.md](data/SOURCE.md).
- Данные скачиваются скриптом `src/download_data.py`, файл уже лежит в репозитории.

## Структура проекта

```
weather-project/
├── README.md                  ← этот файл
├── report.md                  ← 5 выводов + ограничение данных
├── requirements.txt
├── data/
│   ├── source.csv             ← исходные данные (1 464 строки)
│   └── SOURCE.md              ← откуда данные, лицензия, колонки
├── src/
│   ├── download_data.py       ← скачивание CSV из Open-Meteo
│   ├── load_data.py           ← чтение CSV (модуль csv), типизация
│   ├── analysis.py            ← функции расчётов + запись results/answers.txt
│   ├── numpy_block.py         ← массивы NumPy, маска, таблица 1464×2, срез
│   └── charts.py              ← 4 графика Matplotlib в charts/
├── results/
│   └── answers.txt            ← результат запуска analysis.py
├── charts/
│   ├── 01_temperature_by_month.png
│   ├── 02_precipitation_by_city.png
│   ├── 03_temperature_histogram.png
│   └── 04_sunshine_vs_temperature.png
├── dashboard/
│   ├── LINK.txt               ← публичная ссылка на DataLens
│   ├── dashboard.png          ← скриншот дашборда
│   ├── DATALENS_GUIDE.md      ← пошаговая инструкция сборки дашборда
│   └── make_mockup.py         ← макет дашборда из данных
└── .gitignore
```

## Как запустить

Нужен Python 3.10+ и две библиотеки:

```bash
pip install -r requirements.txt
```

Дальше по шагам:

```bash
# 1. (необязательно) заново скачать данные из Open-Meteo
python src/download_data.py

# 2. прочитать CSV и посмотреть, что внутри
python src/load_data.py

# 3. посчитать ответы и записать results/answers.txt
python src/analysis.py

# 4. блок NumPy
python src/numpy_block.py

# 5. построить четыре графика в charts/
python src/charts.py

# 6. (необязательно) перерисовать макет дашборда
python dashboard/make_mockup.py
```

Все числа в `results/answers.txt` программа считает при запуске — готовых
значений в файле нет.

## Что считает программа (`src/analysis.py`)

| Пункт задания | Функция | Что получилось |
|---|---|---|
| 1. Сколько строк прочитано | `count_rows` | 1 464 строки |
| 2. Среднее числового столбца | `mean_temperature` | средняя за год **8,4 °C** |
| 3. Категория с максимумом | `top_category` | самый влажный город — **Сочи**, 1 602 мм |
| 4. Значения по месяцам | `monthly_mean_temperature` | январь −7,5 °C … июль +21,6 °C |
| 5. Сравнение двух групп | `compare_cities` | Москва 6,7 °C / 601 мм против Сочи 14,7 °C / 1 602 мм |
| 6. Своё число | `mean_daily_amplitude` | средний суточный размах **7,8 °C**; дождливых дней 514 |

Функции маленькие и независимые: `daily_mean`, `total_precipitation`,
`precipitation_by_city`, `temperature_by_city`, `monthly_precipitation`,
`rainy_days` и т. д. Всё в одном большом цикле не считается.

Свой расчёт (пункт 6) — формула `temp_max_c - temp_min_c` для каждой строки,
в CSV такого столбца нет.

## NumPy (`src/numpy_block.py`)

- `values` — столбец `temp_max_c`: `shape = (1464,)`, `mean = 12.36`, `max = 33.1`;
- маска `values[values > values.mean()]` — 772 значения выше среднего (52,7 %);
- таблица `table` из двух столбцов (температура и осадки): `shape = (1464, 2)`,
  срез `table[:3, :2]` печатается в консоль;
- маска `table[:, 1] >= 1` — 514 дождливых дней.

Все массивы собираются из `data/source.csv`, а не пишутся вручную.

## Графики

| График | Файл | Тип |
|---|---|---|
| Температура по месяцам | [charts/01_temperature_by_month.png](charts/01_temperature_by_month.png) | линия (4 города) |
| Осадки по городам | [charts/02_precipitation_by_city.png](charts/02_precipitation_by_city.png) | столбцы, ось от нуля |
| Распределение температуры | [charts/03_temperature_histogram.png](charts/03_temperature_histogram.png) | гистограмма |
| Солнце и температура | [charts/04_sunshine_vs_temperature.png](charts/04_sunshine_vs_temperature.png) | точки (`scatter`) |

У каждого графика есть заголовок и подписи осей; сохранение — через
`fig.savefig(..., dpi=160, bbox_inches="tight")`.

## Дашборд Yandex DataLens

- Публичная ссылка лежит в [dashboard/LINK.txt](dashboard/LINK.txt).
- Скриншот — [dashboard/dashboard.png](dashboard/dashboard.png).
- Пошаговая сборка (подключение «Файлы», два вычисляемых поля
  `mean_temp` и `month`, четыре чарта, два селектора, публикация) —
  в [dashboard/DATALENS_GUIDE.md](dashboard/DATALENS_GUIDE.md).
- На дашборде: столбцы по городам, линия по месяцам, круговая диаграмма долей
  осадков, таблица основных значений, фильтры по городу и месяцу.

> DataLens требует входа в аккаунт Яндекс ID, поэтому сам дашборд
> публикуется из аккаунта автора по инструкции выше. Файл `dashboard.png`
> до публикации содержит макет, нарисованный из тех же данных.

## Краткие результаты

- Средняя температура за год — **8,4 °C**; самый тёплый месяц — **июль**
  (+21,6 °C), самый холодный — **январь** (−7,5 °C).
- **Сочи** теплее остальных городов примерно на 8 °C (14,7 °C против
  5,5–6,9 °C) и даёт **46,5 %** всех осадков выборки.
- Дожди идут в **35 %** дней (514 из 1 464), самый влажный месяц — январь
  (3,3 мм в день), самый сухой — сентябрь (1,1 мм в день).
- Подробнее — в [report.md](report.md) и `results/answers.txt`.

## История Git

Проект собирался по шагам, в репозитории больше 10 коммитов:
данные → чтение CSV → расчёты → NumPy → графики → дашборд → README и отчёт.
