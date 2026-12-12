"""Chemistry-first recommendation on REAL olfaction data.

Fits the perceptual basis P from Leffingwell (3,523 molecules, 15 SMARTS
functional groups via RDKit), validates it against the DREAM crowd ratings,
then — for a sample user profile — recommends a GROUP COMPOSITION (the
formulation-first output) and demotes the 39,987-perfume catalog to
similarity anchors.
"""

import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np

from scent_matrix.data_io import build_real_engine, load_crossmodal_seeds
from scent_matrix.olfaction import fit_perceptual_basis_from_pyrfume, validate_on_dream
from scent_matrix.perceptual_basis import VirtualCatalog
from scent_matrix.profile import UserProfile

PYRFUME = str(Path(__file__).resolve().parents[1] / "data" / "external" / "pyrfume")


def shiraz_now() -> float:
    url = ("https://api.open-meteo.com/v1/forecast?latitude=29.5918&longitude=52.5837"
           "&current=temperature_2m&timezone=Asia%2FTehran")
    try:
        with urllib.request.urlopen(url, timeout=20) as r:
            return float(json.load(r)["current"]["temperature_2m"])
    except Exception:
        return 20.0  # offline fallback


def main() -> None:
    t0 = time.time()
    print("=== ۱) مبنای ادراکی از داده‌ی واقعی (Pyrfume/Leffingwell) ===")
    basis, rep = fit_perceptual_basis_from_pyrfume(PYRFUME)
    print(f"molecules: {rep['n_molecules']} | groups: {rep['n_groups']} | "
          f"dropped (dependent): {rep['dropped_dependent_groups']}")
    print(f"covered accords: {len(rep['covered_accords'])}/24 -> {rep['covered_accords']}")

    print("\n=== ۲) اعتبارسنجی بین-دیتاستی (DREAM، رأی جمعیت) ===")
    res = validate_on_dream(basis, PYRFUME, fit_groups=rep["groups"])
    rs = [v["pearson_r"] for v in res.values()]
    top = list(res.items())[:5]
    for d, v in top:
        print(f"  {d:<10} -> {v['accord']:<9} r={v['pearson_r']:+.3f}")
    print(f"  ... mean r = {np.mean(rs):+.3f} ({sum(1 for r in rs if r > 0)}/{len(rs)} positive)")

    print("\n=== ۳) موتور کاتالوگ (۳۹٬۹۸۷ عطر واقعی) + پروفایل کاربر نمونه ===")
    eng = build_real_engine(str(Path(__file__).resolve().parents[1] / "data"))
    chain = eng["chain"]
    M_S, unmapped = load_crossmodal_seeds(str(Path(__file__).resolve().parents[1] / "data"),
                                          chain.feature_names)
    user = UserProfile(frequency=0.62, color_hue=0.30, mood="calm", body_type=1.1,
                       traumas=["chlorine_detergent"], city="Shiraz")
    u = user.need_vector(chain.feature_names, M_S,
                         bio_defaults=np.full(24, 0.15))
    T = shiraz_now()
    print(f"user: f=0.62, hue=0.30, mood=calm | {user.city} now: {T:.1f}C")

    print("\n=== ۴) خروجی حالت B: فرمولاسیون (ترکیب گروه‌های عاملی) ===")
    vc = VirtualCatalog(basis, catalog_A=chain.A, catalog_names=chain.perfume_names)
    caps = {j: 0.40 for j in range(basis.P.shape[0])}   # diversity: no group above 40%
    x, profile_virtual = vc.recommend_composition(u, allergen_caps=caps)
    gs = rep["groups"]
    order = np.argsort(-x)
    print("  composition:", ", ".join(f"{gs[j]}={x[j]:.2f}" for j in order if x[j] > 0.01))
    print("  virtual accord profile (top):",
          ", ".join(f"{chain.feature_names[j]}={profile_virtual[j]:.2f}"
                    for j in np.argsort(-profile_virtual)[:6]))

    print("\n=== ۵) کاتالوگ تنزل‌یافته به لنگرهای شباهت ===")
    for a in vc.nearest_catalog_anchors(profile_virtual, top=5):
        print(f"  cos={a['cosine']:.3f}  {a['name'][:60]}")

    print("\n=== ۶) خروجی حالت A برای مقایسه: پیشنهاد کاتالوگی مستقیم ===")
    res_chain = chain.run(u, T_env=T, B_type=user.body_type)
    for r in res_chain.ranking[:3]:
        print(f"  #{r['rank']} {r['perfume'][:56]:<56} score={r['score']:.3f}")
    print(f"\ntotal: {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
