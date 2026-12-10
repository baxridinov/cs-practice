from pathlib import Path

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np

charts = Path("charts")
charts.mkdir(exist_ok=True)


def main() -> None:
    # Задание 1. Посещения библиотеки
    days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    visitors = [42, 55, 61, 58, 76, 33, 18]

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(days, visitors, marker="o", linewidth=2, color="#2563eb")
    ax.set_title("Посещения библиотеки за неделю")
    ax.set_xlabel("День недели")
    ax.set_ylabel("Посетители, чел.")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(charts / "01_library.png", dpi=150)
    plt.close(fig)

    # Задание 2. Выбор факультативов
    courses = ["Python", "Английский", "Дизайн", "Робототехника"]
    students = [34, 21, 17, 28]

    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.bar(courses, students, color="#16a34a")
    ax.bar_label(bars, padding=3)
    ax.set_title("Запись на факультативы")
    ax.set_xlabel("Факультатив")
    ax.set_ylabel("Студенты, чел.")
    ax.set_ylim(0, 40)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(charts / "02_courses.png", dpi=150)
    plt.close(fig)

    # Задание 3. Время на дорогу
    travel_minutes = np.array([
        8, 10, 12, 12, 14, 15, 15, 16, 17, 18,
        18, 19, 20, 20, 21, 22, 23, 24, 25, 26,
        28, 30, 32, 35, 37, 40, 42, 45, 48, 52,
    ])

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.hist(travel_minutes, bins=6, color="#f59e0b", edgecolor="black")
    ax.set_title("Время на дорогу до университета")
    ax.set_xlabel("Время, мин")
    ax.set_ylabel("Число студентов")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(charts / "03_travel_time.png", dpi=150)
    plt.close(fig)

    # Задание 4. Подготовка и тест
    study_hours = [1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, 6]
    test_score = [42, 47, 51, 56, 58, 64, 67, 71, 74, 81]

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.scatter(study_hours, test_score, s=70, alpha=0.7, color="#dc2626")
    ax.set_title("Подготовка и результат теста")
    ax.set_xlabel("Подготовка, часы")
    ax.set_ylabel("Баллы")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(charts / "04_study_score.png", dpi=150)
    plt.close(fig)

    # Задание 5. Две панели
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))

    axes[0].plot(days, visitors, marker="o", linewidth=2, color="#2563eb")
    axes[0].set_title("Посещения библиотеки")
    axes[0].set_xlabel("День недели")
    axes[0].set_ylabel("Посетители, чел.")
    axes[0].grid(True, alpha=0.3)

    bars = axes[1].bar(courses, students, color="#16a34a")
    axes[1].bar_label(bars, padding=3)
    axes[1].set_title("Запись на факультативы")
    axes[1].set_xlabel("Факультатив")
    axes[1].set_ylabel("Студенты, чел.")
    axes[1].set_ylim(0, 40)
    axes[1].grid(axis="y", alpha=0.3)

    fig.suptitle("Данные студенческого кампуса")
    fig.tight_layout()
    fig.savefig(charts / "05_two_panels.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
