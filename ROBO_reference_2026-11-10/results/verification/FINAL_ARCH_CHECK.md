# Final Architecture Verification — Scent-Matrix Synthesis
**Verifier:** final independent re-verification agent (read-only; this report is the only write)
**Date:** 2026-11-08
**Inputs:** `docs/01_ARCHITECTURE.md` (read in full, 1531 lines), all 21 modules of `src/scent_matrix/`, all 15 test files, `scripts/demo.py`, `docs/IMPLEMENTATION_MAP.md`, prior audit `results/verification/AGENT_C_REPORT.md`
**Method:** full re-read of the source of truth and the entire implementation, per-fix code + runtime verification, regression sweep, fresh skeptical pass.

---

## 1. Per-fix verdicts (the 7 findings of AGENT_C_REPORT)

### Fix 1 — `spectral.py detect_collisions` real eigenvalue-band comparison → **CONFIRMED**
- `src/scent_matrix/spectral.py:83` — new parameter `eigenvalue_rel_tol: float = 0.05`.
- `spectral.py:105-106` — the tautology `abs(self.s[comp]-self.s[comp])` is gone; strengths are now per-perfume projection magnitudes on the shared component: `si, sj = abs(coords[i, comp]), abs(coords[j, comp])` and `same_strength = abs(si - sj) / (max(si, sj) + 1e-12) <= eigenvalue_rel_tol`.
- `spectral.py:113-115` — `strength_i`, `strength_j`, `same_eigenvalue_band` recorded per collision.
- Test: `tests/test_spectral.py:90-102` (`test_collision_strength_band_both_branches`) constructs near-identical direction AND strength and asserts `same_eigenvalue_band is True` for pair (0,1).
- Runtime verification (independent of the shipped test): I built a proportional-rows matrix (`[[0.3,0.4,0],[0.6,0.8,0],...]`, cosine = 1.0000, strengths 0.4843 vs 0.9687) — the flag correctly returns **False**, and the shipped-test matrix correctly returns **True**. The criterion is now non-vacuous in both directions.
- Interpretation note (sound): the doc's literal "near eigenvalues" is a property of the shared component and would be trivially equal for two perfumes on the same eigenvector — exactly why the old code degenerated. Comparing the perfumes' *projection strengths* on the shared axis is the only non-degenerate per-perfume reading and is documented in the code comment (`spectral.py:102-104`).
- Residual nuances (see fresh findings F1/F2): the flag is informational-only and the False branch is untested by name.

### Fix 2 — genuinely surjective non-injective test → **CONFIRMED**
- `tests/test_cross_modal.py:63-75`. `L = [[1,0,0],[0,1,0]]` is 2×3 with rank 2 = output dimension → genuinely surjective onto R² and non-injective (ker = span(e3), dim 1).
- Asserts `d["surjective"]`, `not d["injective"]`, `d["ambiguity_dimension"] == 1`, and — the substance the old test lacked — two kernel-differing inputs `x1=[0.3,0.7,0.0]` vs `x2=[0.3,0.7,5.0]` produce the identical output (`np.allclose(cm(x1), cm(x2))`). This is exactly the §5.5 "distinct profiles collide into one recommendation" design case.
- Underlying semantics verified in `src/scent_matrix/cross_modal.py:73-83` (`is_surjective` = rank == rows; `diagnose`).

### Fix 3 — pipeline step 3 wires M_S/M_B via `sensory_input`/`bio_input` → **CONFIRMED**
- `src/scent_matrix/pipeline.py:110` — `run(..., sensory_input=None, bio_input=None)` parameters; `pipeline.py:125-137` — when `u_raw` is absent, the chain itself builds the need vector as `M_S(f,c) + M_B(bio)` (clipped to [0,1]), raising `ValueError` if an embedding is not configured (`pipeline.py:130-135`). Trace key `step3_embeddings_used` at `pipeline.py:147-151`.
- Fields `M_S`/`M_B` declared at `pipeline.py:77-78`; the manual pre-computation the old journey test needed is no longer required.
- Test: `tests/test_pipeline.py:145-153` passes raw modalities and asserts both embeddings fire.
- Runtime verification: an embedding-only run reproduces exactly `clip(M_S(f,c))` in `step1_2_u_normalized` (checked numerically). The wiring is real, not a trace string.

### Fix 4 — step 13 real `OperatorChain.calibrate` + `L_final` block form → **CONFIRMED**
- `src/scent_matrix/pipeline.py:264-301` — a real method: GD over (alpha, beta) via `GradientDescentCalibrator` (numerical gradient), whose objective sets `F_total.b_phys.coupling.alpha/beta` and **runs the full chain** per sample, then writes the tuned coefficients back in place.
- Mutation propagates: `CouplingMap.two_way` / `PhysicalBlock.matrix()` rebuild the matrix from the current coefficients on every call (`src/scent_matrix/coupling.py:38-47, 74-75`) — no stale cached matrix.
- `L_final` field (`pipeline.py:79`) realizes §9.4's block form inside the chain at step 10 (`pipeline.py:197-206`): `context_contribution = L_final @ t` (`t = F_total x` from step 4), separate trace entry `step10_S_block_form = A_final @ context_contribution`, fused into S as `u_eff = u_adjusted + context_contribution`. This is what makes alpha/beta actually drive S — verified at runtime: changing alpha 0.2→0.9 changes S (not allclose), and the shipped test's calibration is therefore not gradient-blind.
- Test: `tests/test_pipeline.py:157-177` — realized_S generated with alpha*=0.9, calibration from theta0=[0.2,0.2]. Runtime replication: tuned alpha = **0.8773** (well inside the 0.15 tolerance), beta = 0.2153, loss 0.08816 → 8e-05 over 150 steps. `step13_hook` trace (`pipeline.py:260`) now points at this runnable method.
- Note (not a defect): GD sees alpha/beta only when `L_final` is set and samples carry `raw_context`; without L_final the coupling does not reach S. The test sets both, and the map documents the dependency (justification #6).

### Fix 5 — Ψ_trauma clip-normalized before the hormone bridge → **CONFIRMED**
- `src/scent_matrix/pipeline.py:182-185`: `psi_norm = clip_outliers(np.asarray(Psi_trauma, dtype=float).ravel(), 0.0, 1.0)` before `cb["bridge"].delta_h(psi_norm)`. `clip_outliers` = `np.clip` into the legal range (`src/scent_matrix/robustness.py:26-29`).
- This matches the psi reference registry already used by `ContextVector.normalized` (psi_lo=0, psi_hi=1 — `src/scent_matrix/context.py:46-52`, under which z = x) and the [0,1] validation of mask weights (`context.py:121-122`): ψ's native semantic scale is [0,1], so clip-to-registry is the consistent step-2 treatment; the raw out-of-range values the old audit flagged can no longer reach `Δh = TΨ`.

### Fix 6 — `__init__.py` exports psychometrics/manifold → **CONFIRMED**
- `src/scent_matrix/__init__.py:33` — `from .psychometrics import likert_mean, semantic_differential, qualitative_matrix`; `:34` — `from .manifold import ChemPsychTranslator, paired_manifold_embedding`.
- Runtime: `from scent_matrix import likert_mean, qualitative_matrix, ChemPsychTranslator, paired_manifold_embedding` succeeds from a clean interpreter against package root.

### Fix 7 — IMPLEMENTATION_MAP updated → **CONFIRMED**
- `docs/IMPLEMENTATION_MAP.md:65` — run block now reads `# 117 tests`, matching the suite I ran (117 passed).
- New rows: line 48 (§14 step 13 / part2 §10 — `pipeline.OperatorChain.calibrate`, "actual GD on α,β inside the chain"), line 49 (§9.4 block form in-chain — `L_final` + `step10_S_block_form`), and documented justification #6 at line 76. Rows for manifold/§12.3/§12.4 (lines 58-60) retained.
- Grep sweep: no stale "109 tests"/"114 tests" claim remains anywhere in `docs/`, `scripts/`, or `results/` (the old numbers appear only inside the historical AGENT_C_REPORT itself, which is correct as a historical record).

**Fix score: 7/7 CONFIRMED, 0 NOT-REALLY-FIXED, 0 REGRESSED.**

---

## 2. Test suite (run myself, final state)

```
cd /e/ROBO && /e/ROBO/tools/venv/Scripts/python -m pytest tests -q
117 passed in 5.11s
```

- Delta vs the prior audit's 114: +3 tests (`test_collision_strength_band_both_branches`, `test_step3_embeddings_wired_from_raw_modalities`, `test_step13_calibrate_recovers_alpha`) — exactly the three new tests the fixes promised; nothing dropped or skipped.
- `scripts/demo.py` runs clean and prints the doc's reference numbers (S=[0.72,0.92], S_cold=[0.504,0.944], coupling [40,37]→[40,57]) plus the full-chain ranking with §12.5 explanations.
- Regression sweep on the fix-touched surfaces: `grand_scheme`, `CouplingMap.reference_example`, `worked_example`, block isolation, journey/hospital-trauma, chembio optional layer, projection paths — all still green; the new `run()` parameters are optional and backward-compatible with every existing caller; the `L_final` branch is inert unless configured. **No regressions found.**
- Load-bearing doc numbers still asserted exactly (spot re-checked in the test files): §2.3 matrix, §7.3 (0.72/0.92, A_cold cells, 0.504/0.944, winner B, longevity share >0.9), c_hot/c_cold lists, §9.2 [40,57] and W_int, §12.4 table verbatim, §12.2 z-formula, §8.4 soap mask, §3.4 projector properties (numeric + sympy).

---

## 3. Fresh-pass findings (new — missed by both implementer and first auditor)

Severity scale: minor (small letter-of-doc deviation / thin guarantee) → informational (edge or style, no doc conflict).

- **F1 (minor) — the §4.4 conjunction does not gate the data-team warning.** Doc §4.4 rule 2 is a conjunction: shared eigenvector **and** near eigenvalues ⇒ "practically one perfume" ⇒ rule 3 corrective action. In the implementation the cosine criterion alone admits a pair into `collisions`; `same_eigenvalue_band` is recorded as metadata (`spectral.py:107-117`) but never filters, and `_spectral_refine` warns on any non-empty collision list (`pipeline.py:97-102`). Runtime proof: two proportional perfumes (cosine 1.0, strengths 0.48 vs 0.97, band **False**) still trigger the "request more distinguishing features" warning, though per the doc's conjunction they should not count as practically identical. The over-flag direction is conservative (a data-quality alarm), and the band is exposed to callers — hence minor, not higher. One-line remedy if desired: count only band-True pairs in the pipeline warning.
- **F2 (minor) — test name overpromise: `test_collision_strength_band_both_branches` asserts only the True branch** (`tests/test_spectral.py:90-102`). The False branch works (I verified at runtime, see Fix 1) but no test pins it, so a future regression to a vacuous-True band would not be caught by this test's name-sake branch. Adding a proportional-rows assertion would close it.
- **F3 (informational) — `sensory_input`/`bio_input` silently ignored when `u_raw` is also passed** (`pipeline.py:125-137`: the embedding path runs only `if u_raw is None`). Runtime-verified. An explicit `ValueError` (or documented precedence) would be cleaner; no doc rule is violated since §14 step 3 says embeddings are used "if needed".
- **F4 (informational) — degenerate all-zero need vector crashes step 11**: `run(u_raw=np.zeros(m))` reaches `cosine_similarity(0, row)` which raises `ValueError("cosine similarity is undefined for zero vectors")` (`scoring.py:41-43`, `pipeline.py:215`). Pre-existing (not introduced by the fixes), message is explicit, and a zero preference is out-of-scope input — but a graceful fallback would be more robust.
- **F5 (informational) — Fix-3 test asserts range only**: `test_step3_embeddings_wired_from_raw_modalities` checks `step1_2_u_normalized >= 0` and the trace flags, not that the values equal `M_S(f,c)+M_B(bio)`. The wiring itself is correct (verified numerically at runtime), so this is test-strength, not a code gap.
- **F6 (informational, pre-existing; first audit's I7) — dead-code expression still present**: `tests/test_pipeline.py:75` `t = chain.step_trace if False else chain.F_total(x)`. Harmless; assertions after it are real.
- **F7 (informational) — `GradientDescentCalibrator.fit` references `step` after the loop** (`calibration.py:60-69`); with `max_steps=0` it would raise `UnboundLocalError`. Unreachable in current usage (calibrate uses 60/150).
- **F8 (informational, consistent with prior audit's judgment) — in-chain step-13 calibration tunes α/β only**; w_i recovery is tested in `test_cost_calibration.py` and data-driven T in `manifold.py`, but M_Ψ and M entry calibration exist only as tested patterns, not in-chain knobs. Doc §14 step 13 lists all of them; the first audit accepted the synthetic-data scope, and `OperatorChain.calibrate` + `GradientDescentCalibrator` now provide the runnable pattern for each.
- **F9 (informational) — package `__init__` still omits a few symbols** (`grand_scheme`, `explain_ranking`, `CQLSchemaExporter`, `null-projector helpers`) beyond the G6-mandated psychometrics/manifold pair. All reachable via submodules; cosmetic.

Nothing found that contradicts any formula, number, symbol, pipeline step, ADR, or open-problem realization of `01_ARCHITECTURE.md`. All 30 §13 rows, all 13 §14 steps, and every load-bearing numeric example remain implemented and tested; the previous audit's ten informational items (I1–I10) are unchanged except I10's transient failure, which did not recur (deterministic 117/117 on my run).

---

## 4. Final verdict

**COMPLETE-WITH-MINOR-GAPS** — one notch from fully closed.

- All 7 prior findings are genuinely and correctly fixed (7/7 CONFIRMED, with runtime evidence, not just green tests).
- No regressions: 117/117 tests pass, demo reproduces the doc's reference numbers, all exact-value assertions intact.
- What keeps it from COMPLETE: F1 — the §4.4 "near eigenvalue" criterion, now correctly computed, still has no decision-making role in the corrective-action warning (letter-of-doc conjunction not enforced) — and its companion F2 (the False branch unpinned by any test). These are small, conservative-direction, and fixable in a few lines; everything else on the fresh pass is informational edge-polish.
