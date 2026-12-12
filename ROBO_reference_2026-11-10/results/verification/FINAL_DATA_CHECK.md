# FINAL DATA CHECK — Independent Verification of the Data Lead's Claims
**Verifier:** Final data-verification agent · **Date:** 2026-11-08
**Scope:** independent audit of `E:\ROBO\data` (45 CSVs + raw/ + validate.py) against `E:\ROBO\docs\03_DATA_REQUIREMENTS.md` and the self-reported claims in `E:\ROBO\results\data\DATA_REPORT.md` ("PASS 46/46").
**Method:** re-ran the validator; recomputed every headline number with my own pandas/numpy code; traced 7 specific values to `data/raw/` artifacts and to live PubChem/PubMed; audited all 38 DS ids. No dataset or tool file was modified (throwaway scripts were kept in the system temp dir; the recorded VALIDATION_REPORT.txt was backed up before the validator re-run and the re-run output is byte-identical).

---

## 1. Validator re-run vs recorded report

| Item | Result |
|---|---|
| Command | `/e/ROBO/tools/venv/Scripts/python data/validate.py` (from `E:\ROBO`) |
| Exit code | 0 |
| Output | **byte-identical** to recorded `results/data/VALIDATION_REPORT.txt` (`diff` clean) |
| Summary line | `46 PASS / 0 FAIL over 46 checks` — reproduces |

The recorded report is exactly what the shipped validator produces. Caveats on the *checks themselves* (not the claims): the R2 PASS criterion tests zero-variance columns and |r|>0.98 pairs but does **not** enforce rank==24 in the pass boolean (rank is only printed); DS-B2 has no provenance sub-check in the validator. I therefore re-derived those numbers independently — see §2; the printed claims are true.

## 2. Independent spot-checks (my own computations)

### DS-A1 catalog
- **Rows: 58,825 × 24 columns.** All 18 doc03-§2 schema columns present (plus 6 extra: rating_value, rating_count and 4 provenance columns).
- Duplicates on (brand, name_en): **0**. Raw Parfumo CSV has 59,325 rows with 499 (Brand,Name) dups → 58,825 after dedup. Dedup claim verified.
- launch_year ∈ [1850, 2024], 0 out-of-range, 20,259 NULL (absent in source). price_amount / price_norm / gender_marketing / name_fa / region: **all NULL** (honest — not in source). perfumer 20,334/58,825 non-null.
- concentration_class enum extended with `Other/unknown` (51,268 rows) — acceptable, honest.
- Nitpick: `availability` is a constant `'online_community_listed'` for all rows — a placeholder label, not real availability data (undisclosed in README/report, though semantically true of the source).

### DS-A3 matrix A (the headline claim)
| Claim | My independent computation | Verdict |
|---|---|---|
| long store 192,161 entries | 192,161 rows; 39,987 unique perfumes; 24 features; 0 duplicate (perfume, feature) keys | MATCH |
| wide 39,987 × 24 | (39987, 24); all cells ∈ [0,1] (min 0.0000, max 1.0000); 80.0% zeros | MATCH |
| rank 24/24 | centered SVD rank **24/24** (raw uncentered also 24) | MATCH |
| condition ≈ 6.78 | **6.7822** (centered; uncentered 10.0) | MATCH |
| top-3 eigen-perfumes 43% | **43.0%** | MATCH |
| no near-duplicate features | max pairwise \|r\| across the 24 feature columns = **0.3193** (threshold 0.98) | MATCH |
| ambiguity zone 0.58% | my fresh samples: **0.59%** (seed 2026, n=4000), **0.56%** (seed 99, n=12000) | MATCH |
| entries in [0,1] / no fabricated density | long-store min 0.0182 = 1/1.8·… (harmonic-share formula), max 1.0; density = only observed top-5 accords + note-family shares; **re-derived the value_norm formula from raw and reproduced the exact values** (see §3, trace #5) | MATCH |

Structural note (disclosed by data lead, confirmed by me): 79.7% of wide rows have the 21 accord columns summing to exactly 1 (closure/affine constraint); full rank 24 is restored by the ~20% rows with <5 accords plus the 3 note-family columns. The wide matrix's 0-fill for "not in top-5 accords" is a documented deviation from the strict NULL rule (R3) — the canonical long store is NULL-preserving; the wide file is for SVD/rank analysis only.

### DS-B1 / DS-B2 physics
- **B1: 42 rows**, columns: molecule, cid, temperature_c, vapor_pressure_raw, **unit**, vapor_pressure_pa, source_name, source_url, retrieval_date, confidence (+ temperature_stated_in_source flag). Every row carries molecule + unit + source.
- **Linalool (CID 6549): 0.16 mmHg @25°C → 21.33 Pa; 0.159 mmHg @23.5°C → 21.20 Pa; 21 Pa @25°C.** Order of magnitude at 25°C ≈ 10–100 Pa — **physically plausible** (task's sanity band).
- Unit harmonization verified on all 42 rows (mmHg × 133.322 → Pa).
- B2: 20 molecules; I count 19 non-null BPs of which **17 atmospheric + 2 reduced-pressure (galaxolide 128°C@0.8 mmHg, methyl dihydrojasmonate 110.5°C@0.2 mmHg)** — both correctly flagged `bp_at_reduced_pressure_excluded_from_heuristic` with NULL note_class. 16 VP-at-ref, 17 note-class hints — all match the validator line.
- Quality caveats: (a) several PubChem VP values for the same molecule disagree by up to 4 orders of magnitude (e.g., vanillin 0.000118 vs 1.0 mmHg; alpha-terpineol 0.03 vs 5 mmHg) — kept with confidence 0.5 rather than adjudicated; downstream Clausius–Clapeyron fitting must filter. DATA_REPORT's "42 **experimental** vapor-pressure observations" is slightly generous — the source_name honestly says "experimental/computed". (b) The BP-threshold note-class heuristic labels classic **top notes as "heart"** (limonene BP 175.5°C → "heart"; eucalyptol 176°C → "heart") — disclosed as `derived_heuristic`, but perfumery-incorrect; doc03 DS-A5 requires such inconsistencies be flagged, which the method column does, yet consumers should not treat note_class_hint as truth.

### DS-C1 crossmodal
- **19 rows; `citation` non-null 19/19; `source_url` non-null 19/19** (all PubMed URLs); `effect_size_r` NULL 19/19 (direction-only abstracts — no invented r). n_sample filled only where the abstract states it (e.g., 25 for Hanson-Vaux 2013). Verified all 12 distinct cited PMIDs exist in `raw/pubmed_abstracts.xml` and spot-verified 3 against live PubMed (see §3).
- Note: 19 entries is **just below** doc03's phase-1 target band of 20–40; the status label "gathered" is slightly generous, but the count is reported honestly.

### DS-G1 weather
- 336 rows; `t_env_norm` recomputed = (T+10)/55 clipped: **exact match all 336**. **All 336 hourly temperatures AND humidities match `raw/openmeteo_tehran_20261025_20261107.json` exactly** (e.g., 2026-10-25T00:00 → 16.8°C, norm 0.48727).

### Provenance columns (R4) across sampled tables
All 20 sampled delivered tables carry provenance columns (source/source_url/citation, retrieval_date, method or derivation, confidence). NULLs found are explainable: `ds_b1.source_reference` all NULL (source_name+url present instead), `ds_i1.pmid/source_url` NULL for the 3 book references (Strang/Axler/Buck&Axel — no PMID exists), `ds_c4.confidence_interval` all NULL (magnitudes PENDING calibration), `ds_d2.pmid` NULL on the audit-note row. Compliant in substance.

### DS-A2 / seeds
- 40 features, 24 `active_v0.1` (ids 1–24 = 21 accords + musky/amber/vanillic) + 16 PENDING (bitterness, coolness, projection, longevity, …) — PENDING rows carry real 0/1 anchors and derivation rules. Matches report.
- Lesson-number honesty verified: DS-C5 (8 rows) and DS-E2 (4 rows) all flagged `lesson_example_doc03` with low confidence; DS-F3's α=β=0.5 flagged "prescribed STARTING point, not a result".

## 3. Traceability / fabrication check — 7 values sampled (5 required)

| # | Dataset | Value | Trace result |
|---|---|---|---|
| 1 | DS-B1 | linalool VP 0.16 mmHg@25°C → 21.3315 Pa | `raw/pubchem_view_Vapor_Pressure_6549.json` contains exactly `0.16 [mmHg]`, `0.159 mm Hg at 23.5 °C`, `Vapor pressure, Pa at 25 °C: 21` — the 3 linalool rows derive 1:1. **Live PubChem PUG View (CID 6549) re-fetched today: identical three strings.** TRACED |
| 2 | DS-D3 | skin_ph 4.93±0.45 (n=330) | `raw/pubmed_abstracts.xml` PMID 18489300 abstract states verbatim: "multicentre study (N = 330) … average pH dropped from 5.12 +/- 0.56 to 4.93 +/- 0.45 … 'natural' skin surface pH is on average 4.7 … range from pH 4.0 to 7.0" — **all 4 D3 values are verbatim from the abstract**. Live eutils confirms: Lambers et al., Int J Cosmet Sci 2006. TRACED |
| 3 | DS-C1 | Spence 2011 tutorial review citation | Live PubMed eutils: PMID 21264748 = "Crossmodal correspondences: a tutorial review.", C. Spence, Atten Percept Psychophys, 2011 — matches rows 18–19. Also verified live: PMID 8837406 = Gilbert et al. 1996 "…the color of smells". TRACED |
| 4 | DS-G1 | first hourly temp 16.8°C @ 2026-10-25T00:00 | Exact match to raw Open-Meteo JSON; 336/336 temps and 336/336 humidities identical. TRACED |
| 5 | DS-A3 | perfume 3534 (Ard Al Zaafaran "Al A'Ayaan"): amber=0.25, musky=0.125, vanillic=0.125 | Raw Parfumo row has no accords but 8 pyramid notes (Apple, Vanilla / Ambergris, Rose, Spices / Amber, Sandalwood, White musk): amber-family 2/8=0.25, musk 1/8=0.125, vanilla 1/8=0.125 — **formula reproduced exactly**. Same for accords: pid 14273 (Powdery,Fresh,Floral,Sweet → 0.48/0.24/0.16/0.12 = harmonic-rank shares) and pid 46580 (musky=amber=1/9). TRACED |
| 6 | DS-H1 | allergen #25 "methyl 2-octynoate (methyl heptine carbonate)", CID 8092 | `raw/cas_check_methyl_heptine_carbonate.json`: CID 8092, IUPAC "methyl oct-2-ynoate". **Live PubChem synonyms for CID 8092 include both "methyl heptine carbonate" and "methyl 2-octynoate"** — the 26-labels→25-distinct-chemicals claim verified. TRACED |
| 7 | DS-A1 | "Vétyver (Eau Fraîche Parfumée)", Roger & Gallet, 2003, rating 7.0, accords Fresh/Citrus/Synthetic/Floral/Aquatic | Exact row exists in `raw/parfumo_data_clean.csv` with identical fields. TRACED |

**Zero untraceable values. Zero fabrication indicators.** The raw/ directory (75 artifacts) genuinely backs the delivered tables, and live external re-fetches match the raw artifacts.

## 4. Coverage audit — every DS id in doc03 vs actual status

Doc03 defines **38** DS ids (A1–A6, B1–B6, C1–C5, D1–D6, E1–E4, F1–F4, G1–G3, H1–H2, I1–I2). All 38 are covered by the DATA_REPORT status table (in 31 rows via grouping). Verified per file:

| DS id | Report status | My finding | Honest? |
|---|---|---|---|
| A1 | gathered, 58,825 | confirmed (58,825; traced to raw) | YES |
| A2 | gathered, 40 (24 active) | confirmed 40 / 24 active / 16 PENDING | YES |
| A3 | gathered, 192,161 / 39,987×24 | confirmed + rank/cond reproduced | YES |
| A4 | stub | 0 rows, 9-col schema | YES |
| A5 | partial, 20 molecules | volatility_classes 20 rows; functional-groups stub 0 | YES |
| A6 | stub | 0 rows | YES |
| B1 | partial, 42 obs | confirmed 42 | YES |
| B2 | partial, 20 | confirmed 20 | YES |
| B3–B6 | stubs | all 0 rows with schemas | YES |
| C1 | gathered, 19 | 19 rows, all cited; note: below doc phase-1 min of 20 (disclosed number, generous label) | YES (nitpick) |
| C2 | instrument+stub, 20/0 | testdef 20 rows + 0-row response stub | YES |
| C3 | instrument+stub, 21/0 | itembank 21 + 0-row stub | YES |
| C4 | partial, 9 | 9 rows, magnitudes NULL | YES |
| C5 | seed, 8 | 8 rows, lesson_example flagged | YES |
| D1 | stub | 0 rows, 19-col schema | YES |
| D2 | lit+stub, 3/0 | 3 lit rows incl. honest citation-audit note re doc03's unverifiable "Fialová 2016 Living together" | YES |
| D3 | lit+stub, 4/0 | 4 values, all verbatim from Lambers abstract | YES |
| D4/D5/D6 | stubs | 0 rows each | YES |
| E1 | vocab+stub, 10/0 | 10 + 0 | YES |
| E2 | seed, 4 | 4, lesson-flagged | YES |
| E3/E4 | stubs | 0 rows each | YES |
| F1/F2 | stubs | 0 rows each | YES |
| F3 | seed, 2 | 2, flagged as lesson starting points | YES |
| F4 | stub | 0 rows | YES |
| G1 | sample, 336 | 336, exact raw match | YES |
| G2 | vocab, 6 | 6 | YES |
| G3 | stub | 0 rows | YES |
| H1 | gathered, 25 | 25 allergens; synonymy verified live; conservative mask 1.0 | YES |
| H2 | stub | 0 rows | YES |
| I1 | gathered, 15 | 15 refs; 12 PMIDs verified in raw XML (+3 books) | YES |
| I2 | gathered, 10 | 10 sources w/ license notes | YES |

**Coverage verdict: HONEST.** Every status label matches the files; no stub is passed off as data; every seed/lesson number is flagged; blockers table (DATA_REPORT §6) is consistent with the stubs. Two prose errors in the report (see §5) do not affect the status table.

## 5. Concerns found (all minor; none invalidate the PASS)

1. **Wide-matrix 0-fill** (ds_a3_matrix_A_wide.csv): "absent from top-5 accords" stored as 0.0, which conflicts with doc03 R3's strict NULL-until-completion rule. It is disclosed in README, DATA_REPORT §4, and the validator output, and the canonical long store complies — but downstream users must never treat wide-zeros as measured zeros. Also the 21 accord columns are closed (sum=1) for ~80% of rows — do not fit sub-models on the accord block alone without dropping one column/centering (the validator emits this recommendation).
2. **DS-B1 value spread:** PubChem experimental/computed VP values for the same molecule differ by up to 4 orders of magnitude (vanillin 0.0157 vs 133 Pa; alpha-terpineol 5.3 vs 666 Pa). Kept with confidence=0.5, raw strings preserved — but the report's phrase "42 experimental vapor-pressure observations" overstates; some are computed estimates. Downstream c(T) fitting must filter (e.g., prefer `temperature_stated_in_source=True` entries).
3. **DS-B2/A5 note_class heuristic misclassifies top notes** (limonene, eucalyptol, linalool→"heart"). Labeled as heuristic everywhere, but conflicts with perfumery convention; doc03 asked for such inconsistencies to be flagged — the method column does, yet the labels will mislead naive joins.
4. **Prose count inconsistencies in DATA_REPORT:** header says "35 DS ids" (doc03 defines 38, all covered); §1 says "18 atmospheric boiling points" (file: 19 non-null BP = 17 atmospheric + 2 reduced-pressure; validator line says "19 with atmospheric BP"); §5.3 says 78% closure (I measure 79.7%). Cosmetic, but should be corrected.
5. **DS-C1 "gathered"** at 19 entries vs doc03 phase-1 target 20–40 (count honestly reported; label generous). DS-I1 gathered at 15 refs vs target 20–50 (same pattern).
6. **DS-A1 `availability` constant** `'online_community_listed'` — a placeholder label, not observed availability; README says price/gender are NULL-honest but doesn't mention this constant. Minor.
7. **CAS stored as floats** in DS-H1 (e.g., 111126.0 for 111-12-6) — values verified correct, but leading-zero CAS numbers would be corrupted by this representation; recommend storing as strings.

## 6. Final verdict

# DATA-VERIFIED-WITH-CONCERNS

- The headline claim **PASS 46/46 reproduces byte-identically**, and every material number I recomputed independently (58,825 catalog rows; 192,161 long entries; 39,987×24; rank 24/24; cond 6.78; 43% top-3 variance; 0.56–0.59% ambiguity zone; 42 B1 obs; 19/19 C1 citations; 336 G1 rows; 25 allergens) **matches**.
- **No fabrication detected**: 7/7 sampled values traced to raw artifacts, and 4 of them re-verified against live PubChem/PubChem-synonyms/PubMed-eutils today. The no-fabrication policy (raw-traceable / derived-labeled / lesson-flagged / NULL) is genuinely enforced.
- The coverage/status table is **honest** for all 38 DS ids.
- The concerns above (wide-matrix 0-fill semantics, B1 experimental-vs-computed spread, heuristic note-classes, prose count errors, two "gathered" labels slightly below doc minimums, constant availability column, CAS-as-float) are minor, mostly self-disclosed, and actionable — they warrant recording before the ML team consumes the data, but do not undermine the PASS.

**Recommendation to the team:** accept the dataset for MVP use with the long-format DS-A3 as canonical; apply concern #1's SVD caution, filter DS-B1 per concern #2 before any Clausius–Clapeyron fit, treat note_class_hint as heuristic only, and fix the four prose errors in DATA_REPORT.
