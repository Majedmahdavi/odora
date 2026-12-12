# Scent-Matrix Synthesis — Data Manifest (E:\ROBO\data)

Built 2026-11-08 by the Data Lead (Agent B) per `docs/03_DATA_REQUIREMENTS.md`.
**No-fabrication policy:** every number traces to `data/raw/` artifacts (raw JSON/XML/CSV),
pure deterministic arithmetic on them (labeled `derived_*`), or is verbatim from doc03
lesson examples (labeled `lesson_example`, confidence ≤ 0.3). Everything else is NULL / PENDING.

## Provenance rule (all tables)
Every delivered table carries `source_name` / `source_url` / `retrieval_date` (2026-11-08 unless noted)
and where applicable `method` / `confidence`. `data/validate.py` enforces this (R4).

## Primary sources (raw artifacts in `data/raw/`)
| Source | What | Files | License |
|---|---|---|---|
| Parfumo via TidyTuesday 2024-12-10 | 59k perfumes: accords, note pyramids, ratings | `parfumo_data_clean.csv` (12.8 MB), `gh_blob_perfume.json` | no explicit license; research use, cite Parfumo + TidyTuesday |
| PubChem PUG REST + PUG View | 20 fragrance molecules: MW, formula, XLogP, TPSA, SMILES, InChIKey, experimental vapor pressure, boiling point | `pubchem_prop_*.json`, `pubchem_view_*.json` | public domain |
| NCBI PubMed eutils | 12 verified abstracts (crossmodal, skin pH, diet-body odor) | `pm_search_*.json`, `pubmed_abstracts.xml` | public |
| Open-Meteo Archive (ERA5) | 336 hourly Tehran temps/humidity | `openmeteo_tehran_*.json` | CC BY 4.0 |
| EUR-Lex 1223/2009 Annex III | EU fragrance allergen list | encoded in `ds_h1_allergen_list.csv` | official journal |

## Datasets
| DS id | File(s) | Status | Rows | Notes |
|---|---|---|---|---|
| DS-A1 | `ds_a1_catalog.csv` | GATHERED | 58,825 | price/gender honestly NULL (absent in source); 25 implausible years NULLed |
| DS-A2 | `ds_a2_features.csv` | GATHERED | 40 | 24 active (accord/note-derived), 16 PENDING panel/lab, all with 0/1 anchors |
| DS-A3 | `ds_a3_matrix_A.csv` (long, observed-only) + `ds_a3_matrix_A_wide.csv` (assembled) | GATHERED | 192,161 entries / 39,987×24 | rank 24/24, cond 6.78, top-3 eigen-perfumes 43% variance |
| DS-A4 | `ds_a4_formulation_stub.csv` | STUB | 0 | needs GC-MS or published formulas |
| DS-A5 | `ds_a5_volatility_classes.csv` (20 molecules) + `ds_a5_functional_groups_stub.csv` | PARTIAL | 20 / 0 | from PubChem; note_class = documented BP-threshold heuristic |
| DS-A6 | `ds_a6_commercial_stub.csv` | STUB | 0 | weekly snapshots, Phase 2 |
| DS-B1 | `ds_b1_vapor_pressure.csv` | PARTIAL | 42 obs | PubChem experimental headings, harmonized to Pa |
| DS-B2 | `ds_b2_temperature.csv` | PARTIAL | 20 | BP + VP@refT per molecule; c(T) derivation later (Clausius–Clapeyron) |
| DS-B3..B6 | `ds_b3..b6_*_stub.csv` | STUB | 0 | need panel / controlled-room studies |
| DS-C1 | `ds_c1_crossmodal.csv` | GATHERED | 19 | every row cites a fetched PubMed abstract; effect sizes honestly NULL |
| DS-C2 | `ds_c2_psychophysics_testdef.csv` + `ds_c2_response_schema_stub.csv` | INSTRUMENT + STUB | 20 / 0 | 2D pilot (8 log-spaced freqs + 12 hues) |
| DS-C3 | `ds_c3_likert_itembank.csv` + response schema stub | INSTRUMENT + STUB | 21 / 0 | item bank incl. doc03 blue↔coolness example |
| DS-C4 | `ds_c4_ms_matrix_registry.csv` | PARTIAL | 9 | literature directions + lesson sign priors; magnitudes PENDING calibration |
| DS-C5 | `ds_c5_concept_feature.csv` | SEED | 8 | lesson_example values flagged, PENDING survey |
| DS-D1 | `ds_d1_lifestyle_stub.csv` | STUB | 0 | questionnaire schema ready |
| DS-D2 | `ds_d2_bodyodor_literature.csv` + `ds_d2_skin_voc_stub.csv` | LIT + STUB | 3 / 0 | **citation audit note: doc03's "Fialová 2016 Living together" not found on PubMed; verified closest paper included** |
| DS-D3 | `ds_d3_bio_reference_values.csv` + biometric stub | LIT + STUB | 4 / 0 | Lambers 2006 skin-pH values (n=330) |
| DS-D4/D5/D6 | stubs | STUB | 0 | Phase 2/3 |
| DS-E1 | `ds_e1_trauma_vocabulary.csv` + user-profile stub | VOCAB + STUB | 10 / 0 | opt-in ethics per doc03 Appendix 3 |
| DS-E2 | `ds_e2_trauma_mask_seed.csv` | SEED | 4 | lesson-prescribed 0.0/0.1/0.5/0.7 values, flagged |
| DS-E3/E4 | stubs | STUB | 0 | Phase 3 / 2 |
| DS-F1/F2 | stubs | STUB | 0 | platform instrumentation; collect from day 1 of beta |
| DS-F3 | `ds_f3_parameter_registry_seed.csv` | SEED | 2 | alpha=beta=0.5 flagged as lesson STARTING points, not results |
| DS-F4 | stub | STUB | 0 | A/B infrastructure Phase 2 |
| DS-G1 | `ds_g1_weather_sample.csv` | SAMPLE | 336 | Tehran hourly, keyless Open-Meteo API |
| DS-G2 | `ds_g2_context_vocabulary.csv` | VOCAB | 6 | occasion enums from doc03 |
| DS-G3 | stub | STUB | 0 | needs factorial field study (α, β) |
| DS-H1 | `ds_h1_allergen_list.csv` | GATHERED | 25 | EU 26 list; PubChem-verified identities incl. methyl-heptine-carbonate = methyl-2-octynoate synonymy; default mask conservative 1.0 |
| DS-H2 | stub | STUB | 0 | Phase 3, genetics partner |
| DS-I1 | `ds_i1_references.csv` | GATHERED | 15 | 12 with fetched abstracts + Strang/Axler/Buck&Axel |
| DS-I2 | `ds_i2_public_sources.csv` | GATHERED | 10 | active + candidate sources with license notes |

## Key derivation rules (transparent, reproducible)
- **DS-A3 accord features:** Parfumo shows the top-k (≤5) community-voted accords in prominence order.
  `value_norm = (1/rank) / Σ_{j=1..k}(1/j)` — a prominence *share* in (0,1] (0 = not in top-5).
- **DS-A3 note-family features (musky/amber/vanillic):** share of declared pyramid notes in the family.
- **DS-A3 wide matrix:** absent accord → 0.0 (semantic: below top-5 detection threshold) — a documented
  modeling choice for SVD/rank analysis; the long-format store keeps unobserved = NULL/absent.
- **DS-B2 note_class_hint:** BP<160 °C → top; 160–250 → heart; >250 → base (atmospheric BP only;
  reduced-pressure BPs excluded). Labeled heuristic, not lab truth.
- **DS-G1 t_env_norm:** (T+10)/55 clipped to [0,1] (doc03 Appendix 1 operational range [−10,+45]).

## Reproduce
```
/e/ROBO/tools/venv/Scripts/python build_datasets.py    # raw -> core tables
/e/ROBO/tools/venv/Scripts/python build_authored.py    # literature/seed/stub tables
/e/ROBO/tools/venv/Scripts/python validate.py          # writes results/data/VALIDATION_REPORT.txt
```

## ماتریس‌های تعریف پروفایل کاربر (نشست ۲۰۲۶-۱۱-۱۰)
پنج ماتریس تعریفِ جدید (همگی seed/جهت، وضعیت PENDING، بدون ادعای کالیبره):
- `ds_c6_response_scales.csv` — نگاشت پاسخ پرسشنامه→عدد (۱۸ سطر، ۶ سوال×گزینه‌ها؛ همان نگاشت‌هایی که در تست زنده دستی بودند، حالا به‌عنوان داده با provenance و پرچم PENDING_CALIBRATION)
- `ds_c4_ms_matrix_aliased.csv` — سطرهای M_S روی اکوردهای موتور از طریق alias (warmth→amber و coolness→fresh، علامت‌ها عین رجیستری اصلی)
- `ds_e5_checkbox_binding.csv` — اتصال چک‌باکس تروما (واژگان کامل ۱۰تایی DS-E1) به سطرهای ماسک DS-E2 + پرچم ۷ شکاف seed
- `ds_d7_mb_seed.csv` — seed ماتریس M_B (پریور متابولیک رژیم/فعالیت، جهت‌ها از Fialová 2016)
- `ds_b7_weartime_anchors.csv` — لنگرهای هرم پوشیدن (top/heart/base = ۲/۶/۱۲ ساعت) به‌عنوان داده، هم‌ارز ثابت کد

تست موجودی/ساختار: `tests/test_definitions.py` (تطابق دامنه‌ها، ارجاعات متقابل، سازگاری sign با رجیستری، هم‌ارزی ثابت کد و داده).
