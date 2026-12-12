# Remaining Work — Complete Inventory
**Project:** Scent-Matrix Synthesis · **Date:** 2026-11-10 · **Status of the core:** formally complete
**Scope of this document:** every known open item, organized by category, with dependencies, effort estimates, and acceptance criteria. Items are ordered by priority within each category.

---

## 1. Machine Learning & Calibration

### ML-P1: Molecular fingerprints instead of 15 functional groups
**What:** Replace the 15 SMARTS-matched binary group columns (Z matrix) with RDKit molecular fingerprints (166-bit Morgan or similar) as the predictor for the perceptual basis P. This moves from the group-level hypothesis (H_grp) to the molecule-level hypothesis (H_mol), which the falsification-lattice theorem (paper §6, Thm 6.2) proved is the correct level: enantiomers refute H_grp but never refute H_mol.
**Why:** Current DREAM cross-dataset validation gives mean r = +0.157 (14/16 descriptors positive). The failures (Musky r = −0.05, Wood r = +0.03) are exactly the families whose chemistry (macrocyclic musks, sesquiterpene skeletons) is invisible at the functional-group level.
**Dependency:** None (data already in `data/external/pyrfume/`).
**Effort:** 1–2 days coding + 1 day evaluation.
**Acceptance:** Mean Pearson r on the DREAM cross-dataset validation ≥ 0.30; no descriptor family below r = −0.10.

### ML-P1b: GoodScents as a third independent validation set
**What:** The GoodScents dataset (27,567 molecules with CIDs) was downloaded but never processed. Use it as a third L3 validation set (fit on Leffingwell, primary validation on DREAM, secondary on GoodScents).
**Dependency:** ML-P1 (better to evaluate the improved predictor).
**Effort:** 1 day (parse odor labels through the same lexicon, run correlation).
**Acceptance:** Per-descriptor correlations reported alongside DREAM results.

### ML-P1c: Lexicon improvements
**What:** The descriptor→accord lexicon (`olfaction.DESCRIPTOR_TO_ACCORD`, 150+ entries) drops descriptors with no accord mapping (reported, not guessed). Notable unmapped families: sulfurous/alliaceous (garlic, onion, cabbage), fatty/waxy, meaty/savory, sour/acid.
**Options:** (a) Add new accord columns for these families (changes the 24-dim space — architecture decision); (b) map to nearest existing accord with documented confidence; (c) leave unmapped.
**Dependency:** None.
**Effort:** 0.5 day per decision round.
**Acceptance:** Unmapped-descriptor rate drops from current ~20% to <10% of Leffingwell labels; unmapped list still reported.

### ML-P2: Iranian psychophysics study execution (per doc 04)
**What:** Run the n ≥ 300 study (20-stimulus 2D grid, 21-item Likert bank, ~15 min per subject, RT < 300 ms exclusion, quota sampling, test-retest n ≥ 60 at 2 weeks). Full protocol in `docs/04_USER_PROFILE_PLAN.md` §2.
**Dependencies:** Ethics approval (§6 of doc 04); instruments (the stimulus grid is defined in `ds_c2_psychophysics_testdef.csv` and the Likert bank in `ds_c3_likert_itembank.csv`; the web-based delivery does not exist yet — see §5 below).
**Effort:** 4–8 weeks (recruitment + data collection + analysis).
**Acceptance:** Cronbach α ≥ 0.70 per modality block; test-retest ICC ≥ 0.70; cross-modal additivity test powered at r ≥ 4σ²(1−ρ)(z+z)²/δ² with α = 0.05.

### ML-P3: Calibration of (α, β, k, w₁..w₃) on real satisfaction data
**What:** The engine has `chain.calibrate()` (gradient descent through the full 13-step pipeline). It has never been run on real data because no satisfaction data (DS-F2) exists. Once first feedback arrives: calibrate coupling coefficients (α, β), temperature slopes (k), and subsystem weights (w₁, w₂, w₃).
**Dependencies:** Product deployment + feedback collection (DS-F2); temperature identifiability conditions must be met (§4 below).
**Effort:** 2–3 days once ≥ 100 feedback events.
**Acceptance:** GD converges (loss decreases monotonically); calibrated parameters logged to the confidential DS-F3 registry; A/B test shows improvement over the uncalibrated baseline.

### ML-P4: Conditional trauma mask decision
**What:** The three-class break-even formula (paper Thm 4.3, implemented in `choose_conditional_model`) decides static vs Kronecker vs full-interaction masks from prevalence data (π₁, π₂). These prevalences are unmeasured.
**Dependencies:** Trauma section of the Iranian study (doc 04).
**Effort:** Decision is instant once π₁, π₂ are measured.
**Acceptance:** Documented decision with the formula's output; if π₁ < (m−1)/L, the conditional-mask module stays unused (no gratuitous complexity).

---

## 2. User Profile & Psychology (Human-Subject Data)

### UP-1: M_S magnitude calibration
**What:** The sensory embedding M_S currently has direction-only (sign) priors from `ds_c4_ms_matrix_registry.csv` (status: PENDING_CALIBRATION). The magnitudes (how strongly pitch/hue map to each accord) need WLS fitting from the study's 2D grid data.
**Dependencies:** ML-P2 (study execution).
**Effort:** 2 days post-study.
**Acceptance:** |weights| fitted with standard errors; sign consistency with the direction priors; cross-validated.

### UP-2: Trauma mask per-user values
**What:** DS-E2 seed values (soap = 0.0, chlorine = 0.1, metallic = 0.7, antiseptic = 0.5) are lesson examples, not survey-calibrated. Per-user and population-level mask weights need the study's trauma section.
**Dependencies:** ML-P2.
**Effort:** 2 days post-study.
**Acceptance:** Mean mask weight per trauma type with SD; at least 3 severity levels distinguished.

### UP-3: 7 trauma vocabulary seed gaps
**What:** `ds_e5_checkbox_binding.csv` flags 7 trauma types (smoke_burn, medicine, insecticide_pest, sour_milk, moist_mold, fuel_solvent, old_powder) from the DS-E1 vocabulary that have NO corresponding DS-E2 mask seed row. The checkbox exists but has no mask to apply.
**Dependencies:** None — can be authored as additional lesson-example seeds immediately, or wait for survey data.
**Effort:** 0.5 day (seed values) or waits for UP-2.
**Acceptance:** Every trauma_id in DS-E1 has a corresponding row in DS-E2 (or is explicitly marked N/A).

### UP-4: M_B metabolic prior calibration
**What:** The `ds_d7_mb_seed.csv` matrix (lifestyle → accord direction priors from Fialová 2016) has direction-only values. Calibration needs the lifestyle section of the study.
**Dependencies:** ML-P2.
**Effort:** 1 day post-study.
**Acceptance:** Weights with confidence intervals; direction consistency with Fialová.

### UP-5: w₁, w₂, w₃ subsystem blend weights
**What:** The vector-summation integration path (`vector_summation(w1, w2, w3)`) has no calibrated weights. Needs satisfaction data + exposure-rank conditions (see INJ-13 in doc 04).
**Dependencies:** ML-P3.
**Effort:** 1 day.
**Acceptance:** Weights on the simplex, non-degenerate, identified from ≥ 2 exposure levels per user.

### UP-6: Cold-start validation (cross-modal inference without purchase history)
**What:** The core product claim ("scent preference inferred from non-sensory channels, day one, no history") has never been validated on real users. This is ML-6 in doc 02.
**Dependencies:** ML-P2 + ML-P3.
**Effort:** 1 week of analysis post-deployment.
**Acceptance:** First-session recommendation quality (cosine to subsequently chosen perfume) significantly above popularity baseline.

---

## 3. Chemistry–Biology Layer (QSPR / E = f^T M h)

### CB-1: Affinity matrix M — no real data, structurally blocked
**What:** The bilinear form E = f^T M h (mechanistic match of formulation to biological state) is fully implemented (`chembio.AffinityMatrix`) but M has zero real entries (DS-D5 stub). Theorem 2.3 proves M is NEVER identifiable from a single biological state — it needs ≥ p linearly independent h observations (different users in different hormonal/metabolic states).
**Dependencies:** Biological data collection (see DA-5 below); this is the hardest data gap in the project.
**Effort:** Data collection is a research program (months); code is ready.
**Acceptance:** rank([h₁..h_r]) = p verified by `is_M_identified()`; M fitted with error bounds.

### CB-2: Hormone bridge T (trauma → HPA → cortisol) — no data
**What:** The matrix T mapping psychological trauma states to hormonal changes (Δh = T·Ψ) is implemented but has no real data (DS-D6 stub). The scientific basis (Vermetten & Bremner 2003; Yehuda HPA work) gives directions, not magnitudes.
**Dependencies:** CB-1 (same biological data collection).
**Effort:** Same as CB-1.
**Acceptance:** T entries with literature-anchored confidence intervals.

### CB-3: Per-perfume allergen mapping
**What:** The EU-26 allergen vocabulary exists (`ds_h1_allergen_list.csv`, 25 substances) and the constraint machinery exists (`GeneticConstraint`, `VirtualCatalog.conservative_group_caps`). But there is no mapping of allergens to the 39,987 catalog perfumes (which perfume contains limonene?).
**Options:** (a) Scrape note pyramids from Parfumo and parse for allergen names; (b) use IFRA/COSING databases; (c) wait for brand disclosure (EU regulation requires it).
**Dependencies:** None for option (a).
**Effort:** 2–3 days (scrape + parse + validate).
**Acceptance:** ≥ 80% of catalog perfumes have at least allergen-family-level mapping; `GeneticConstraint.from_allergies` functional end-to-end.

---

## 4. Data Quality & Context

### DQ-1: Temperature identifiability conditions for calibration data
**What:** The `temperature_identifiability_report()` in `calibration.py` proves that: (a) cold-only data (all T ≤ T_ref) makes the synergy parameter s unidentifiable; (b) constant B makes only the product s(B−1) identifiable. Any calibration data collection must satisfy: ≥ 2 temperature branches + varying B.
**Dependencies:** ML-P3 (satisfaction data must span these conditions).
**Effort:** Data collection constraint, not coding.
**Acceptance:** `temperature_identifiability_report(temps, B_values)["synergy_identifiable"] == True` on the collected data.

### DQ-2: Occasion/season context data for the tensor layer
**What:** The tensor layer (`tensor_layer.ContextTensor`) with CP/Tucker decomposition is implemented and tested but has never been applied to real data. No perfume × feature × occasion (party/work/sport) tensor exists.
**Options:** (a) Scrape occasion tags from Parfumo; (b) infer from day/night + season tags in the catalog.
**Dependencies:** None.
**Effort:** 1–2 days.
**Acceptance:** A real 3-mode tensor with ≥ 3 occasions; CP decomposition with reconstruction error < 0.15.

### DQ-3: Fialová citation correction in doc 03
**What:** The data audit found that "Fialová 2016 *Living together*, Chemical Senses" does not exist on PubMed. The verified paper is Fialová 2016 *Appetite* (PMID 26551789). Doc 03 still has the wrong citation.
**Dependencies:** None (editorial fix).
**Effort:** 5 minutes.
**Acceptance:** Doc 03 cites the correct journal.

---

## 5. Product & Deployment

### PD-1: Web-based psychophysics test delivery
**What:** The 2D stimulus grid (audio + color) is defined as data (`ds_c2_psychophysics_testdef.csv`) but there is no delivery mechanism. A simple web page that: plays the tone, shows the color, collects the odor-analog rating (0–10) and the matched-accord selection.
**Dependencies:** None (builds on existing instrument definitions).
**Effort:** 3–5 days (simple React/Vue page + API).
**Acceptance:**
- Plays each stimulus at the defined frequency/hue
- Records response + RT
- Exports to the DS-C2 response schema (stub exists)

### PD-2: Wiring gaps in the profile pipeline
**What:** Five known wiring gaps (documented in the live-test audit, 2026-11-10):
1. Questionnaire response → numeric scale: `ds_c6_response_scales.csv` exists but no code reads it
2. M_S alias wiring: `ds_c4_ms_matrix_aliased.csv` exists but `load_crossmodal_seeds()` doesn't use it
3. `diet`/`activity` are dead inputs (no consumer — M_B seed exists but isn't wired)
4. Trauma selection per-user: `ds_e5_checkbox_binding.csv` exists but `load_trauma_mask()` applies all seed rows regardless
5. `bio_defaults = 0.15` is a magic constant (now defined in `ds_d7_mb_seed.csv` but not loaded)
**Dependencies:** None (pure coding).
**Effort:** 1–2 days.
**Acceptance:** A single `recommend_for_profile(profile, engine, weather, hours)` API that runs the entire pipeline without any manual steps; end-to-end test with a synthetic profile.

### PD-3: Satisfaction feedback collection (DS-F2)
**What:** No mechanism for collecting user satisfaction ratings after recommendations. Needed for ML-P3 calibration.
**Dependencies:** PD-2 (wiring) + product deployment.
**Effort:** 1–2 weeks (UI + storage + schema).
**Acceptance:** ≥ 100 feedback events with: recommendation, user rating, context (T, B, duration).

### PD-4: A/B testing infrastructure
**What:** The ML plan (doc 05 §3 layer 4) specifies 3 baselines: popularity / simple content-based / chain without sensory block. None implemented.
**Dependencies:** PD-3.
**Effort:** 1 week.
**Acceptance:** Shadow A/B running with ≥ 2 arms; statistically significant result report.

---

## 6. Formalization (Optional / Horizon)

### FZ-1: Lean compilation of scent-matrix theorems
**What:** All key results (degree obstruction, closure, identifiability, break-even formulas, the falsification lattice, the corrigendum) are stated Lean-ready in the paper but never compiled. Sophia's Lean pipeline exists (`lean-mathlib` wrapper in the lab) but the derivation→formalize bridge never fired on scent-matrix content.
**Dependencies:** Sophia lab fixes (A10-derivation pinning was fixed; the formalize-stage compilation on foreign content still needs work).
**Effort:** Days per theorem once the pipeline works; or manual Lean authoring.
**Acceptance:** ≥ 3 theorems compiled with `sorry_count = 0` and banked in `verified_lemmas/store.jsonl`.

### FZ-2: CQL live integration
**What:** The CQL exporter generates schema + CSV instances. The `cql.jar` tool is present (`tools/cql.jar`) but has never been executed on the generated artifacts.
**Dependencies:** None (experimental; investor-gated per BZ-1).
**Effort:** 1 day to test; more if the schema needs iteration.
**Acceptance:** `java -jar cql.jar` runs on the generated schema without errors; a functorial data migration demonstrated.

---

## 7. Sophia Research Questions (Registered but Unexecuted)

These are pre-written, ready-to-inject research questions (INJ-9 through INJ-14, full texts in `docs/04_USER_PROFILE_PLAN.md` §4). They are blocked on Sophia's lab fixes or can be addressed by other analytical means:

| ID | Topic | Blocked on |
|---|---|---|
| INJ-9 | Identifiability of need vector u from questionnaire | Analytical work (no lab dependency) |
| INJ-10 | Additivity test design for cross-modal correspondences | Analytical + study data for parameters |
| INJ-11 | West→Iran hierarchical-Bayes transfer of M_S priors | Study data |
| INJ-12 | π₁/π₂ prevalence measurement design | Study data |
| INJ-13 | w₁..w₃ identification conditions | Satisfaction data |
| INJ-14 | Instrument reliability gates | Study data (partially implemented in `apply_reliability_gates`) |

---

## Summary Table

| Category | Items | Blocking dependency |
|---|---|---|
| ML & Calibration | ML-P1, P1b, P1c, P2, P3, P4 | P1/P1b/P1c: none; P2: ethics; P3/P4: data |
| User Profile | UP-1..UP-6 | UP-3: none; rest: study data |
| Chemistry-Biology | CB-1, CB-2, CB-3 | CB-1/2: biological data; CB-3: none |
| Data Quality | DQ-1..DQ-3 | DQ-1: design constraint; DQ-2: none; DQ-3: editorial |
| Product | PD-1..PD-4 | PD-1/PD-2: none; PD-3/PD-4: deployment |
| Formalization | FZ-1, FZ-2 | FZ-1: pipeline; FZ-2: optional |
| Sophia INJs | 6 questions | Mixed |

**Items with zero external dependency (can start immediately):** ML-P1, ML-P1b, ML-P1c, UP-3, CB-3, DQ-2, DQ-3, PD-1, PD-2, FZ-2.
