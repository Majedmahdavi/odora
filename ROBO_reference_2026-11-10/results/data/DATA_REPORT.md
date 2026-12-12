# DATA REPORT — Scent-Matrix Synthesis (Agent B, Data Lead)
**Date:** 2026-11-08 · **Scope:** gather + validate all datasets of `docs/03_DATA_REQUIREMENTS.md` (35 DS ids) · **Workspace:** `E:\ROBO\data` (nothing outside E:\ROBO was touched)

**VALIDATION VERDICT: PASS — 46/46 checks green** (`E:\ROBO\results\data\VALIDATION_REPORT.txt`, produced by `E:\ROBO\data\validate.py`).

---

## 1. Executive summary
- **Phase-1 core is real and large:** DS-A1 catalog = **58,825 real perfumes** (Parfumo community DB), DS-A2 = **40 defined features** (24 active), DS-A3 = **192,161 observed matrix entries** over **39,987 perfumes × 24 features** — versus doc03's MVP target of 300–1,000 perfumes. Exceeds target by ~40–190×, honestly sourced and NULL-preserving.
- **Linear-algebra health of A:** assembled matrix is **full rank 24/24**, condition number **6.78**, no near-duplicate feature columns (|r|>0.98), "ambiguity zone" (near-identical perfumes, cos>0.999) = **0.58%** of pairs. Top-3 eigen-perfumes capture 43% of variance — a clean basis for the MVP's cosine similarity + first SVD.
- **Physics (DS-B):** 20 key fragrance molecules (linalool, vanillin, geraniol, limonene, …) with PubChem-verified MW/XLogP/TPSA/SMILES/InChIKey + **42 experimental vapor-pressure observations** and **18 atmospheric boiling points** — the raw inputs from which c(T) operators are later derived via Clausius–Clapeyron.
- **Crossmodal backbone (DS-C1):** 19 correspondence entries, each anchored to a **fetched PubMed abstract** (Spence 2011 tutorial review, Crisinel & Spence odor-pitch/shape, Gilbert color-of-smells, Seo sound-odor congruency, Velasco music-odor). Effect sizes left NULL where abstracts state direction only — no invented r values.
- **All 35 DS ids accounted for:** gathered / partial / instrument / seed / stub (headers + README) — see §2. No fabricated values anywhere; lesson-prescribed numbers are kept but explicitly flagged `lesson_example` with confidence ≤0.3.

## 2. Status of every dataset id
| DS id | Status | Rows | Source(s) | Validation |
|---|---|---|---|---|
| DS-A1 | **gathered** | 58,825 | Parfumo via TidyTuesday 2024-12-10 (GitHub blob API; raw.githubusercontent was TLS-blocked) | PASS (provenance, enum, NULL honesty; 25 implausible years NULLed; price/gender NULL = absent in source) |
| DS-A2 | **gathered** | 40 (24 active) | doc03 feature list + Parfumo accord vocabulary (22 tokens, 99.99% coverage) | PASS (unique ids, 0/1 anchors, min/max refs) |
| DS-A3 | **gathered** | 192,161 / wide 39,987×24 | same | PASS (R1 range; R2 rank 24/24 cond 6.78; NULL policy: unobserved = absent rows in long store) |
| DS-A4 | stub | 0 | needs GC-MS / published formulas | PASS (stub, no fabricated rows) |
| DS-A5 | **partial** | 20 molecules | PubChem | PASS |
| DS-A6 | stub | 0 | shop APIs, Phase 2 | PASS (stub) |
| DS-B1 | **partial** | 42 obs | PubChem PUG View experimental headings | PASS (all Pa, plausible T) |
| DS-B2 | **partial** | 20 | PubChem | PASS (reduced-pressure BPs excluded from note-class heuristic) |
| DS-B3–B6 | stubs | 0 | panel / controlled-room studies | PASS (stubs) |
| DS-C1 | **gathered** | 19 | PubMed-fetched abstracts (12 PMIDs) | PASS (citation per row; effect_size NULL-honest) |
| DS-C2 | **instrument + stub** | 20 stimuli / 0 responses | authored 2D pilot per doc03 | PASS |
| DS-C3 | **instrument + stub** | 21 items / 0 responses | authored item bank incl. doc03 blue↔coolness example | PASS |
| DS-C4 | partial | 9 | literature directions + lesson sign priors | PASS (magnitudes NULL PENDING calibration) |
| DS-C5 | seed | 8 | lesson_example values flagged | PASS |
| DS-D1 | stub | 0 | internal questionnaire | PASS |
| DS-D2 | lit + stub | 3 lit rows | Fialová 2016 (Appetite), caloric-restriction 2019 | PASS — **citation audit flag, see §5** |
| DS-D3 | lit + stub | 4 values | Lambers 2006 skin pH (n=330 multicentre) | PASS (raw units kept; normalization at assembly per Appendix-1 rule 3) |
| DS-D4/D5/D6 | stubs | 0 | lab partnerships / Phase 3 | PASS |
| DS-E1 | vocab + stub | 10 types / 0 profiles | authored from doc03 examples | PASS |
| DS-E2 | seed | 4 | lesson-prescribed 0.0/0.1/0.5/0.7 flagged | PASS |
| DS-E3/E4 | stubs | 0 | Phase 3/2 | PASS |
| DS-F1/F2 | stubs | 0 | platform logging (start at beta) | PASS |
| DS-F3 | seed | 2 | α=β=0.5 flagged as lesson STARTING points, not results | PASS |
| DS-F4 | stub | 0 | A/B infra | PASS |
| DS-G1 | **sample** | 336 hourly | Open-Meteo ERA5 (keyless), Tehran 2026-10-25→11-07 | PASS (t_env_norm=(T+10)/55 verified numerically) |
| DS-G2 | vocab | 6 occasions | doc03 enums | PASS |
| DS-G3 | stub | 0 | factorial field study | PASS |
| DS-H1 | **gathered** | 25 allergens | Reg (EC) 1223/2009 Annex III; identities cross-checked on PubChem | PASS (default mask 1.0 conservative) |
| DS-H2 | stub | 0 | Phase 3 genetics | PASS |
| DS-I1 | **gathered** | 15 refs | 12 PubMed-verified + Strang/Axler/Buck&Axel | PASS |
| DS-I2 | **gathered** | 10 sources | used + candidate with license notes | PASS |

## 3. Sources used (with URLs)
- Parfumo community DB via TidyTuesday: https://github.com/rfordatascience/tidytuesday/tree/main/data/2024/2024-12-10 (downloaded through GitHub git-blob API due to blocked raw host)
- PubChem PUG REST / PUG View: https://pubchem.ncbi.nlm.nih.gov/rest/pug/... (20 molecules, raw JSONs in `data/raw/`)
- PubMed eutils: https://eutils.ncbi.nlm.nih.gov/entrez/eutils/ (esearch + efetch XML kept in `data/raw/pubmed_abstracts.xml`)
- Open-Meteo Archive: https://archive-api.open-meteo.com/v1/archive (CC BY 4.0)
- EUR-Lex: https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32003R1223 (allergen list)
- Candidate-but-not-yet-used (registered in DS-I2 with license notes): NIST WebBook (Antoine constants), The Good Scents Company, IFRA standards, FragDB/HuggingFace (143k perfumes for expansion), ORDB.

## 4. Validation results (doc03 global rules)
`E:\ROBO\data\validate.py` — run `/e/ROBO/tools/venv/Scripts/python /e/ROBO/data/validate.py`. **46/46 PASS.**
- **R1 min-max [0,1]:** DS-A3 long & wide, DS-C2 stimulus norms, DS-C5 means, DS-E2 masks, DS-G1 t_env_norm — all in range. Raw-unit tables (DS-B, DS-D3) intentionally unnormalized until matrix assembly (Appendix-1 rule 3: reference min/max from DS-A2), reported via INFO.
- **R2 injectivity:** full rank 24/24, cond 6.78, zero-variance columns none, |r|>0.98 column pairs 0, near-duplicate perfume pairs 0.58%. During validation two real defects were found and **fixed at source**: (a) accent normalization ('fougère'→'fougere' had produced an all-zero column → rank 23/24), (b) header-artifact rows removed. Final state is green.
- **R3 NULL policy:** long-format A stores only observed entries (unobserved = absent = NULL); stubs contain headers and zero rows; Parfumo-absent fields (price, gender, rater_count) are NULL, never guessed. The wide matrix's 0-fill for "not in top-5 accords" is a documented semantic choice (below community detection threshold), kept separate from the canonical long store.
- **R4 provenance:** every delivered table has source/date/method/confidence columns; validator enforces per row.

## 5. Findings & flags for the team
1. **Citation correction needed in doc03:** "Fialová, J., et al. (2016). *Living together: Shared diet and its effect on body odor.* Chemical Senses" was **not found on PubMed** (2026-11-08). The verified Fialová 2016 diet–body-odor paper is "Consumption of garlic positively affects hedonic perception of axillary body odour" (Appetite; PMID 26551789; 42 donors/82 judges). Recorded as an audit row in `ds_d2_bodyodor_literature.csv`; doc03 should correct or supply the exact reference.
2. **EU-allergen synonymy:** PubChem resolves *methyl heptine carbonate* and *methyl 2-octynoate* to the same compound (CID 8092) — the classic "EU 26" list therefore contains 25 distinct chemicals; the 26-label regulation expands to 80+ entries under Reg (EU) 2023/1545 (not yet incorporated — noted in the table).
3. **Structural note on accord shares:** the 21 accord features are prominence shares that sum to ≈1 per perfume (78% of rows sum exactly to 1 in the long store; full rank in the wide matrix is restored by the 3 note-family features). If the ML team builds sub-models on the accord block alone, drop one reference column or center columns before SVD (recommendation emitted by the validator).
4. **Condition number 6.78** — comfortably far from the "ambiguity zone"; 0.58% of perfume pairs are indistinguishable on the current 24 features, i.e., feature-space extension (the 16 PENDING panel features) will further separate them, exactly as doc03 prescribes.
5. **raw.githubusercontent.com is TLS-blocked in this environment** — the Parfumo CSV was pulled via api.github.com blob endpoint; future updates should use the same route.

## 6. What is blocking the PENDING datasets + recommended acquisition protocols
| Dataset(s) | Blocker | Recommended protocol |
|---|---|---|
| DS-A3 PENDING features (bitterness, coolness, metallic, soapy, antiseptic, cold-aromatic, warmth, projection, longevity, volatility, intensity +5) | Needs smellers | Internal panel: 3–7 trained raters × 3 repeats × stratified sample of 100–300 catalog perfumes; Likert 0–10 anchored per DS-A2 anchors; report mean+SD; conflicts smoothed with rank-k approximation (doc03) |
| DS-B2/B3/B4/B5/B6, DS-G3 (c(T), off-notes, breakpoints, T×B synergy, α/β) | Climate-controlled room + wearers | Phase-2 panel: 5–10 volunteers × 4 key temperatures (5/25/40 + one 35°C step point) × fixed humidity/airflow; blotters + skin; piecewise regression for breakpoints; factorial design to separate T from B; fit Clausius–Clapeyron on DS-B1 curves for molecule-level priors |
| DS-C2/C3 responses (the Iranian psychophysics study — "DA-3") | Participants | Online 2AFC + Likert instrument already defined (`ds_c2_psychophysics_testdef.csv`, `ds_c3_likert_itembank.csv`): **target n≥300 Persian-speaking respondents** (doc03 Phase-1 min; 500–1,000 for Phase 2), 20 stimuli + 21 items ≈ 15 min/session; log-frequency normalization; drop RT<300 ms; reverse items for pattern checking; demographic_bucket mandatory (doc03 Appendix 3 fairness rule); compare against DS-C1 Western priors to quantify cultural deviation |
| DS-D1 profiles | Platform users | Ship questionnaire at signup; 300+ users Phase 1; Köppen mapping from city |
| DS-D2/D3 (skin VOC, h vector) | Lab partnership + ethics | 20–30 volunteer pilot (Phase 1–2): GC-MS of axillary/neck headspace + saliva cortisol AM/PM + Sebumeter + skin pH; separate informed consent; Fialová-paradigm diet manipulation (garlic/red-meat arms) for the diet→VOC coefficients |
| DS-D5/D6, DS-E3, DS-H2 (affinity M, trauma→hormone, conditional masks, OR variants) | Phase-3 funding | As doc03: synthetic-sebum release assays + QSPR lit for M; clinical-lit extraction (PTSD↔cortisol) with CI for T; opt-in in-platform conditional-trauma tests for Kronecker structure; 100–500 genotyping volunteers for OR variants |
| DS-F1/F2/F3/F4 | Product live | Instrument events (view/try/rate/repurchase) + post-recommendation feedback from first beta day; α, β, w₁..w₃ fit by gradient descent on F1+F2 only — registry schema ready (`ds_f3_parameter_registry_seed.csv`), keep confidential per IP advice (doc03 Appendix 3) |

## 7. File map
```
E:\ROBO\data\
  README.md                    manifest (this info, per-DS)
  build_datasets.py            raw -> A1/A2/A3/B1/B2/A5/G1  (reproducible)
  build_authored.py            literature/seed/stub tables   (reproducible)
  validate.py                  global quality rules -> VALIDATION_REPORT.txt
  raw\                         75 raw artifacts (Parfumo CSV 12.8MB, PubChem JSONs,
                               PubMed XML, Open-Meteo JSON, GitHub API JSONs)
  ds_*.csv                     45 delivered tables (see README.md manifest)
E:\ROBO\results\data\
  VALIDATION_REPORT.txt        46/46 PASS (2026-11-08)
  DATA_REPORT.md               this report
```
