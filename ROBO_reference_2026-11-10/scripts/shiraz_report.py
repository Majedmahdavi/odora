"""Shiraz, right now: hour-by-hour + 2-hour-outing recommendations.

Fetches today's hourly forecast for Shiraz (Open-Meteo, keyless), builds the
real-data engine (39,987 perfumes, PubChem-calibrated physics), and reports
top recommendations per time slot with brand names — once per-hour
(instant) and once with the wear-duration model for a 2-hour outing
(the duration extension of §7.4's evaporation functions; the architecture
itself names time only as a third-axis context, not wear-duration).
"""

import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np

from scent_matrix.data_io import build_real_engine
from scent_matrix.wear_time import DurationAwareEvaporation

SHIRAZ = {"lat": 29.5918, "lon": 52.5837, "city": "Shiraz"}
SAMPLE_SLOTS = ["06:00", "09:00", "12:00", "15:00", "18:00", "21:00"]
OUTING_STARTS = ["08:00", "12:00", "16:00", "20:00"]
OUTING_HOURS = 2.0


def fetch_hourly() -> dict:
    url = (
        f"https://api.open-meteo.com/v1/forecast?latitude={SHIRAZ['lat']}"
        f"&longitude={SHIRAZ['lon']}&hourly=temperature_2m&forecast_days=1&timezone=Asia%2FTehran"
    )
    with urllib.request.urlopen(url, timeout=30) as r:
        d = json.load(r)
    return dict(zip(d["hourly"]["time"], d["hourly"]["temperature_2m"]))


def main() -> None:
    temps = fetch_hourly()
    eng = build_real_engine(str(Path(__file__).resolve().parents[1] / "data"))
    chain = eng["chain"]
    need = np.zeros(len(chain.feature_names))
    for f, v in [("woody", 0.9), ("vanillic", 0.8), ("musky", 0.7), ("citrus", 0.4), ("fresh", 0.3)]:
        need[chain.feature_names.index(f)] = v

    print(f"=== {SHIRAZ['city']} — امروز (Open-Meteo) ===")
    print(f"temp range: {min(temps.values()):.1f}..{max(temps.values()):.1f} C\n")

    print("--- الف) پیشنهاد لحظه‌ای به تفکیک ساعت ---")
    for slot in SAMPLE_SLOTS:
        T = temps[f"2026-11-09T{slot}"]
        res = chain.run(need, T_env=T, B_type=1.0)
        top = res.ranking[0]
        print(f"{slot}  {T:4.1f}C  →  #1 {top['perfume'][:60]}  score={top['score']:.3f}")

    print(f"\n--- ب) خروج ۲ ساعته (decay مدت پوشیدن، شروع در ساعات مختلف) ---")
    base_evap = chain.evaporation
    for start in OUTING_STARTS:
        T = temps[f"2026-11-09T{start}"]
        chain.evaporation = DurationAwareEvaporation(base_evap, chain.feature_names, hours=OUTING_HOURS)
        res = chain.run(need, T_env=T, B_type=1.0)
        chain.evaporation = base_evap
        top3 = res.ranking[:3]
        print(f"\nشروع {start} ({T:.1f}C) — پنجره‌ی {OUTING_HOURS:.0f} ساعته:")
        for r in top3:
            print(f"   #{r['rank']} {r['perfume'][:58]:<58} score={r['score']:.3f}")

    # a cooler profile for morning vs a fresher one for noon, to show the
    # context actually changing the winner
    print("\n--- ج) اثر ساعت روی پروفایل متفاوت (نیاز تازه/مرکباتی) ---")
    fresh_need = np.zeros(len(chain.feature_names))
    for f, v in [("citrus", 0.9), ("fresh", 0.8), ("green", 0.5), ("fruity", 0.4)]:
        fresh_need[chain.feature_names.index(f)] = v
    for slot in ("07:00", "13:00", "21:00"):
        T = temps[f"2026-11-09T{slot}"]
        res = chain.run(fresh_need, T_env=T, B_type=1.0)
        top = res.ranking[0]
        print(f"{slot}  {T:4.1f}C  →  #1 {top['perfume'][:60]}  score={top['score']:.3f}")


if __name__ == "__main__":
    main()
