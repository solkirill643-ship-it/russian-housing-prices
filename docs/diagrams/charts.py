"""Графики инженерной части статьи: воронка очистки и время этапов. Данные берутся из results/*.json."""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "results"
OUT = ROOT / "docs" / "img"


def load(name):
    return json.loads((RES / f"{name}.json").read_text(encoding="utf-8"))


def fmt(n):
    return f"{n:,}".replace(",", "\u00a0")


def funnel():
    q = load("01_quality")
    total = lambda key: sum(r[key] for r in q)
    steps = [
        ("Все строки исходника сделок", total("all_rows")),
        ("Жилые помещения, тип договора ДКП", total("residential_dkp_rows")),
        ("…из них строки с одним договором", total("single_dkp_rows")),
        ("…из них после проверки валюты,\nплощади и цены (основная выборка)", total("usable_dkp_rows")),
    ]
    fig, ax = plt.subplots(figsize=(9.2, 3.4), layout="constrained")
    labels = [s[0] for s in steps][::-1]
    values = [s[1] for s in steps][::-1]
    colors = ["#146b72", "#4f9aa0", "#8fc0c4", "#c9dfe1"]
    bars = ax.barh(labels, values, color=colors)
    for bar, v in zip(bars, values):
        share = 100 * v / steps[0][1]
        ax.text(v + steps[0][1] * 0.01, bar.get_y() + bar.get_height() / 2,
                f"{fmt(v)}  ({share:.1f}%)".replace(".", ","), va="center", fontsize=9)
    ax.set_xlim(0, steps[0][1] * 1.32)
    ax.set_xlabel("Число строк, млн")
    ax.spines[["top", "right"]].set_visible(False)
    ax.xaxis.set_major_formatter(lambda x, _: f"{x / 1e6:.0f}")
    fig.savefig(OUT / "cleaning_funnel.png", dpi=150, facecolor="white")
    plt.close(fig)


def timings():
    t = load("10_pipeline_seconds")
    t.pop("total")
    r = load("13_research_seconds")
    names = {
        "01_quality": "Аудит качества (01)",
        "17_filter_sensitivity": "Сценарии очистки (17)",
        "stage_deals": "Запись Parquet (24 файла)",
        "02_quarterly_regions": "Региональные квартальные медианы (02)",
        "03_northwest_cities": "Города Северо-Запада (03)",
        "04_contract_types": "ДКП и ДДУ (04)",
        "05_housing_coverage": "Покрытие жилфонда (05)",
        "06_join_coverage": "Соединение цен и домов (06)",
        "07_focus_blocks": "Кварталы Петербурга и области (07)",
        "08_cian_coverage": "Покрытие Циан (08)",
        "09_spb_offer_vs_contract": "Сделки и предложения, СПб (09)",
        "18_city_source_comparison": "Сравнение 15 городов (18)",
        "19_statistical_price_flags": "Флаги необычных цен (19)",
    }
    rows = [(names[k], v) for k, v in t.items()]
    rows += [("Сопоставимые группы и бутстрэп (11, 16)", r["matched_panel"]),
             ("Связь с жилфондом (12)", r["housing_associations"])]
    rows.sort(key=lambda x: x[1])
    fig, ax = plt.subplots(figsize=(9.2, 4.6), layout="constrained")
    ax.barh([x[0] for x in rows], [x[1] for x in rows], color="#146b72")
    for i, (_, v) in enumerate(rows):
        ax.text(v + 0.2, i, f"{v:.2f}".replace(".", ",") + " с", va="center", fontsize=8.5)
    ax.set_xlim(0, max(v for _, v in rows) * 1.15)
    ax.set_xlabel("Время выполнения этапа, с (локальный режим, 6 потоков)")
    ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(OUT / "stage_timings.png", dpi=150, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    funnel()
    timings()
