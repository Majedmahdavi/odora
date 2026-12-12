# Session-5 Integration Verification — READ-ONLY audit

**Date:** 2026-11-09 · **Auditor:** independent verification pass
**Scope:** `unification.py`, `perceptual_basis.py`, `linearity.py`, `calibration.temperature_identifiability_report`, `__init__.py` exports, both new test files, `IMPLEMENTATION_MAP.md` — all checked against `results/paper/SCENT_MATRIX_THEOREMS.md` (§2, §5, §6, §3.3) and `results/sophia/SESSION4_REPORT.md`.
**Suite:** `python -m pytest tests -q` → **173 passed in 5.51s** (as expected; no regressions).
No file was modified except this report.

---

## A. Math fidelity, theorem by theorem (with independent derivations)

### Thm 2.1 (degree obstruction) vs `unification.py` — VERIFIED

*My derivation.* `wᵀS(x) = wᵀAFx + wᵀc` is affine in x; `E(x)=xᵀQx` is quadratic. Identity for all x ⇒ at x=0: `wᵀc=0`; comparing coefficients of the scalar t in `x ↦ tx`: `FᵀAᵀw = 0` and `xᵀQx ≡ 0 ⇔ Q+Qᵀ=0` (so E≡0 as a function). Hence *any* identity is the trivial 0=0, and "identity forces vanishing" means exactly: `FᵀAᵀw ≈ 0` **and** `wᵀc ≈ 0`.

*Implementation.* `degree_obstruction` (`src/scent_matrix/unification.py:76-88`) checks exactly these two quantities (lines 80-82) and returns `identity_possible_only_trivially` = both vanish — i.e. the flag is True precisely when `wᵀS(x) ≡ 0`, so the only possible identity is trivial. This mirrors the theorem's content (it is *not* a generic impossibility test): when the flag is False, no identity exists at all; when True, the identity exists but both sides are ≡0. The Q+Qᵀ=0 conclusion is recorded in the `note` field (line 86-88) rather than checked — acceptable, since it is a property of E, not of w.

*Numerics (B6):* for the null-space readout the flag is True and `|wᵀS(x)| ≈ 1e-16` on random x; for a generic readout the flag is False with `|wᵀS(x)| ≈ 1.4`. Matches.

*Paper-level remark (no module impact):* Thm 2.1's final clause "F invertible and A full column rank ⇒ w=0" is loose: `FᵀAᵀw=0` with F invertible gives `Aᵀw=0`, whose kernel has dim n−m for a tall full-column-rank A (n≫m here), so nonzero vanishing readouts *do* exist — the new test itself constructs one. w=0 would require A full **row** rank. The module wisely does not implement that clause.

### Thm 2.2 (solvability with h≡h₀) vs `readout_solvability` — VERIFIED

*My derivation.* Matching coefficients in `wᵀAFx + wᵀc = xᵀGᵀ(Mh₀)` gives the linear condition `Gᵀy = b` with `y = Mh₀`, `b = FᵀAᵀw`, plus `wᵀc = 0`. For h₀≠0 the map M ↦ Mh₀ is surjective onto R^k (take `M = y h₀ᵀ/‖h₀‖²`), so y is free ⇒ solvable iff `b ∈ col(Gᵀ)`. For h₀=0 only y=0 is reachable ⇒ need `b = 0`. Overall: solvable ⟺ `wᵀc=0` AND (`b=0` OR (`h₀≠0` AND `b ∈ col(Gᵀ)`)).

*Implementation.* `src/scent_matrix/unification.py:27-50`: `b = F.T@A.T@w` (line 33), `cond_const` (34), `b_zero` (35), range test via lstsq consistency (41-42), `solvable = cond_const and (b_zero or (‖h₀‖>0 and in_range))` (43). This is **exactly** the derived condition, both branches.

*Numerics (B5/B5b):* brute-force ground truth built from the explicit vec-map `M ↦ GᵀMh₀` (column-by-column, rank-consistency test): **0 mismatches in 600 random trials** (unsolvable cases) and **0 failures in 2×300 constructed solvable cases** (b placed in col(Gᵀ) by construction with h₀≠0; b=0 via null-space readouts with h₀=0 and h₀≠0).

### Thm 2.3 (ambiguity k(p−1)) vs `ambiguity_dimension` — VERIFIED

*My derivation.* For h₀≠0, `{M: Mh₀=v} = M₀ + {N: Nh₀=0}`; each of the k rows of N lies in h₀⊥ ⊂ R^p (dim p−1) ⇒ dim = k(p−1). With the Gᵀ-constraint `GᵀMh₀ = b`, the kernel gains exactly ker(Gᵀ): dim = k(p−1) + dim ker(Gᵀ).

*Implementation.* `src/scent_matrix/unification.py:21-24` returns `k*(p-1) + dim_ker_GT` — both parts correct, and the extra term is documented as the Gᵀ-constraint contribution. Test values 8 / 0 / 6 check out arithmetically. The vector/scalar identification conditions (rank[h₁..hᵣ]=p, ≥kp spanning rank-ones, rank G=k) are documented in the module docstring (lines 9-11) and implemented elsewhere (`chembio.identifiability_requirements`, per IMPLEMENTATION_MAP) — not this module's job.

### Thm 5.1 (identifiability + OLS) vs `PerceptualBasis.from_molecule_data` — VERIFIED

*Check.* Paper: `P̂ = (ZᵀZ)⁻¹ZᵀYR`, unique ⟺ rank Z = G. Implementation (`perceptual_basis.py:67-80`): rank gate via `identifiability_report` raising `ValueError` when rank Z < G (74-78) — Thm 5.1(i)/(iii) enforced; `Q_hat = solve(ZᵀZ, ZᵀY)` then `P = Q_hat @ R` (79-80) ≡ the paper's formula.
*Numerics (B1):* fresh full-rank world (n=200, G=6, D=10, m=24, no noise): max|P̂−P| = 3.6e-15 (exact recovery). Rank-deficient Z correctly raises (test + my rerun).
*Column logic:* `partial_R_identifiability` (`perceptual_basis.py:36-45`) marks a column identifiable iff the R-column has a nonzero entry — consistent with Thm 5.1(ii) (column a with `R_{:,a}=0` carries no information) and with session-4 item (f); the docstring honestly cites "session-4 (f)" since §5 states the row(Z) constancy rather than the zero-column rule.

### Thm 5.2 (simplex closure) — VERIFIED

*My derivation.* x∈Δ ⇒ xᵀP ∈ Δ²³ for all x ⟺ P≥0 and P·**1**=**1**; with row-normalization closure becomes *linear* (the paper's design corollary).
*Implementation.* Constructor (`perceptual_basis.py:51-63`): rejects entries < −1e-12, clips, divides rows by row sums ⇒ P·1 = 1 with P≥0; `profile` = x@P (83-87).
*Numerics (B2):* max|P·1−1| = 1.1e-16; max `closure_residual` over 200 random simplex points = 4.4e-16 (≈0).
*Edge note:* a zero row is left as zero (line 61 guards ÷0), which breaks P·1=1 for that row — benign edge, not exercised by tests.

### Thm 5.3 (validation bound) — VERIFIED

*Formula check.* Standard perturbation algebra gives `P̂−P = (X̃ᵀX̃)⁻¹X̃ᵀ(E − ΔP)` ⇒ `‖P̂−P‖_F ≤ (‖E‖_F + ‖Δ‖₂‖P‖_F)/σ_min(X̃)`. Implementation (`perceptual_basis.py:95-102`) is verbatim, with full-rank guard on X̃.
*Numerics (B11):* 200 Monte-Carlo proxy-noise runs (E=0, Δ ~ 0.01·N): **0 violations** of the bound; max err/bound ratio 0.34. The bound genuinely holds as implemented (the test only checks monotonicity — see D).

### Thm 5.4 (allergen polyhedron) — VERIFIED

`allergen_constraints` (`perceptual_basis.py:127-134`) returns `δ·B Hᵀ` acting on group coordinates x (with w = Hᵀx), i.e. constraint `(δBHᵀx)_a = δΣ_g x_g Σ_{m∈g} B_{am} ≤ ℓ_a`. For single-molecule allergens this reduces exactly to the paper's conservative caps `δ x_{g(a)} ≤ ℓ_a`; for multi-molecule groups it over-estimates load (assumes every molecule in the group carries its B at full group mass) — a conservative **inner** approximation, matching the paper's "تقریب درونیِ محافظه‌کارانه". Verified numerically: 2-carrier group at x_g=1 gives bound 2.0 vs worst actual 1.0 (conservative); single-molecule case gives the exact cap. `conservative_group_caps` (136-143) = min of limits over allergens per group ✓.

### Thm 5.5 (sample size) — VERIFIED

Derivation: Var(Q̂ entry) = σ²G/n under balanced ZᵀZ = (n/G)I ⇒ n ≥ σ²G/η². `required_molecules` = ⌈σ²G/η²⌉ (`perceptual_basis.py:28-33`) with η>0 guard ✓. Paper §7.5 cases: G=24: 0.01·24/0.0025 = 96 and 0.04·24/0.01 = 96 — module returns 96/96 (pinned in test, recomputed by me). ✓

### VirtualCatalog — VERIFIED (with one LOW numerical caveat)

* `recommend_composition` (`perceptual_basis.py:146-177`) maximizes ⟨need, xᵀP⟩: objective line 166 `-need @ (x @ P)` ✓; simplex via eq-constraint + [0,1] bounds ✓; allergen caps as ineq `caps − δ·x[gs] ≥ 0` (line 161) = exactly `δ·x_g ≤ cap_g` ✓.
  *Vertex fallback (lines 170-174):* objective is linear in x with coefficient vector `P@need`, so the unconstrained-simplex LP optimum is the vertex `argmax(P@need)` — the fallback is the **exact** solution, correctly gated on `res.success` failure with no caps. ✓
  *Numerics (B9):* 30 random worlds — SLSQP path is within **3.4e-4** of the exact `linprog` optimum (with and without caps); no cap violations at δ=0.7. Minor suboptimality, plus a gating quirk: `if allergen_caps:` (line 156) treats `{}` as unconstrained but the fallback condition `allergen_caps is None` (line 170) excludes `{}` — inconsistent edge case (LOW).
* `nearest_catalog_anchors` (179-193): true cosine `A@v/(‖A_row‖·‖v‖)` with zero-norm guard; order verified against manual computation (identical top-5, values match to 1e-12). ✓

### Thm 6.1/6.2 (lattice + refutation map) — VERIFIED (one encoding note)

Cell-by-cell against the paper table (paper lines 127-133; True = refutes):

| phenomenon | paper H_grp | code | paper H_mol | code | paper H_proj | code |
|---|---|---|---|---|---|---|
| enantiomer descriptors, equal intensity | refutes | True ✓ | does **not** refute | False ✓ | refutes (projective) | True ✓ |
| dose-dependent intensity | refutes | True ✓ | refutes | True ✓ | **"—"** | False (encoding) |
| dose-dependent quality | refutes | True ✓ | refutes | True ✓ | refutes | True ✓ |
| pure masking (inside cone) | refutes | True ✓ | refutes | True ✓ | does **not** refute | False ✓ |
| emergent direction (outside cone) | refutes | True ✓ | refutes | True ✓ | refutes | True ✓ |

`REFUTATION_MAP` (`linearity.py:32-38`) matches all 15 cells, with one caveat: the paper's "—" (no statement) for dose-dependent-intensity × H_proj is encoded as `False` ("does not refute"). Defensible (λ(x) absorbs any intensity curve ⇒ indeed does not refute) but lossy; the convention should be documented (LOW). `MIN_LEVELS_TO_DISTINGUISH_GATING = 3` (line 29) matches paper Thm 4.2 ("m≥3 لازم است").

### Cone lemma (`cone_classification`) — VERIFIED

*My check:* v ∈ cone{m₁,m₂} ⟺ nonneg least-squares residual = 0 ⟺ unconstrained lstsq weights a ≥ 0 **and** residual ≈ 0. Implementation (`linearity.py:41-54`) does exactly that (inside = a ≥ −tol, classification additionally requires residual < 1e-6).
*Numerics (B8):* 400 random mixtures, cross-checked against `scipy.optimize.nnls`: **0 mismatches**.

### Thm 6.3 (enantiomer misfit) — VERIFIED

*My derivation:* group level predicts one p for both; min over p of ‖d_R−p‖²+‖d_S−p‖² attained at p*=(d_R+d_S)/2 giving exactly ½‖d_R−d_S‖².
*Implementation & numerics (B7):* `enantiomer_misfit_bound` (`linearity.py:57-61`) = 0.5·‖·‖²; equals the closed-form optimum 7.073361873879 to 12 digits (and BFGS confirms).

### Thm 6.4 (statistical tests) vs `linearity.py` — **ONE HIGH BUG (df), rest verified**

**(a) Power formula — VERIFIED.** `factorial_power` (`linearity.py:64-72`) = ⌈4σ²(1−ρ)(z_{1−α/2}+z_{1−β})²/δ²⌉ ✓. *My computation:* z₀.₉₇₅=1.959964, z₀.₈=0.841621, (z+z)²=7.848880 ⇒ σ=0.1,δ=0.1,ρ=0: 31.3955→**32**; ρ=0.5: 15.6978→**16**; σ=0.2: 125.5821→**126**. Module returns 32/16/126 — all three paper §7.5 numbers exact.

**(b) Interaction contrast — VERIFIED.** `factorial_additivity_test` (`linearity.py:75-92`): with equicorrelation ρ across cells, Var(ȳ₁₁−ȳ₁₂−ȳ₂₁+ȳ₂₂) = 4σ²(1−ρ)/n; code hardcodes ρ=0 (documented, line 79) and computes z = [(full contrast)/2]/[√(4σ²/n)/2] = full contrast / √(4σ²/n) — the /2 factors cancel, so the z-statistic and p-value are correct. Cosmetic: the returned `contrast` is *half* the interaction contrast (line 83) — confusing label, not a wrong test; `n = min(len)` while means use full arrays (inconsistent only for unequal cell sizes).

**(c) Projective residual test — c(a) VERIFIED, df WRONG (BUG-1).**
- c(a): `c_a = 1 + a₁² + a₂² + (1−a₁−a₂)²` (`linearity.py:109`) is verbatim the paper's factor (paper line 140). Fidelity ✓ (see Note-3 for a paper-level empirical remark).
- Statistic `n‖R‖²/(s²c(a))` with R = (I−Π̂)m̂₁₂, Π̂ onto col[P̂m̂₁, P̂m̂₂] (`linearity.py:103-112`) ✓ verbatim.
- **df:** `linearity.py:111` computes `df = m*(m-1)//2` = **276** for m=24. The paper Thm 6.4 (line 140) and §7.5 (line 163) state **χ²₂₂** with 95% critical **33.92**; SESSION4_REPORT lines 39 and 51 likewise say χ²₂₂. *My derivation:* R is the projection of a 24-dim Gaussian onto the orthogonal complement of the 2-dim span{P̂m̂₁,P̂m̂₂} ⇒ df = m − 2 = **22**. *Empirical proof (B12):* simulating H_proj with cell noise, the mean statistic is **22.03** (≈ χ²₂₂'s mean 22; χ²₂₇₆'s mean is 276). Also no integer m solves m(m−1)/2 = 22 (m=7→21, m=8→28), so the module's own docstring "(d = 22 for m = 24 accords)" (`linearity.py:98`) contradicts its own formula — the author evidently knew the paper's 22 and mis-derived the general expression. **Conclusion: the paper is right (df = m−2 = 22 for m=24); module, test (`test_linearity.py:85` pins `df == 276`), module header (line 9), and IMPLEMENTATION_MAP line 120 ("χ²₂₇₆") are all wrong/propagating.** Impact: the module's implicit 95% critical value is 315.7 instead of the paper's 33.92 — e.g. a statistic of 60 gives p = 2.2e-5 (df=22) vs p ≈ 1.0 (df=276); the test becomes so conservative it will essentially only reject for enormous residuals, defeating its stated purpose (session-4 decision item 3: validate P with this test).

**(d) Affine regime bound:** `affine_regime_error_bound` = L‖h‖²/2 (`linearity.py:124-127`) ✓ trivial; Stevens-n<1 caveat is docstring-only, as in the paper's one-line statement.

### `temperature_identifiability_report` vs paper §3.3 — VERIFIED

`calibration.py:84-115`. Semantics checked against the paper's φ(T,B) = Δ + s(B−1)max(Δ,0) (§3.2 Thm 3.3):
- **Cold-only (all T ≤ T_ref):** on the cold branch max(Δ,0)=0 ⇒ φ = Δ, independent of s and B — verified numerically (φ identical for s=0 vs s=5), and the module returns "s unidentifiable: cold-branch-only data never engages the hinge" ✓.
- **Constant B:** only the product s(B−1) enters the hot branch ⇒ module's "only the product s(B−1) is identified (constant B)" ✓ (immediate from φ; correctly gated `not all_cold`).
- **Raw-score caveat:** the scale-invariance theorem (§3.3 Thm 3.4: uniform k-shift scales all g_j, cosine unchanged ⇒ only k_i−k_j identifiable) is present as the `metric_caveat` string and matches the paper's corollary and the RY-5 revision note in `GradientDescentCalibrator`'s docstring ✓. It is documentation, not a computed property of the user's objective — acceptable for a report function, but the module cannot detect a cosine objective itself.
- Citation nit: cold-only/constant-B derive from §3.2's φ; §3.3 proper is the scale-invariance theorem. Minor.

---

## B. Numerical spot-checks (all run by me, seeds noted in transcript)

| # | check | result |
|---|---|---|
| B1 | exact P recovery, full-rank synthetic (G=6,D=10,m=24, noise 0) | max err **3.6e-15** ✓ |
| B2 | closure after row normalization (200 simplex points) | max P·1−1 = 1.1e-16; max closure_residual **4.4e-16** ✓ |
| B3 | power: 4σ²(1−ρ)(z+z)²/δ², z's computed independently | 31.3955→32, 15.6978→16, 125.5821→126 = module 32/16/126 ✓ |
| B4 | χ² criticals | ppf(.95, 22) = **33.9244** (= paper's 33.92); ppf(.95, 276) = **315.75** (= module's implicit critical) — df bug quantified |
| B5/B5b | readout_solvability vs brute-force vec-map | 600 random + 600 constructed solvable/branch cases: **0 mismatches** |
| B6 | degree obstruction semantics | vanishing w: flag True, |wᵀS| ~ 1e-16; generic w: flag False, |wᵀS| ~ 1.4 ✓ |
| B7 | enantiomer misfit vs actual LS optimum | bound = closed-form optimum = 7.073361873879 (12 digits) ✓ |
| B8 | cone_classification vs scipy NNLS (400 trials) | **0 mismatches** ✓ |
| B9 | recommend_composition vs exact linprog (30 worlds, ±caps, δ=0.7) | no cap violations; optimality gap ≤ **3.4e-4** (SLSQP tolerance) |
| B10 | nearest_catalog_anchors cosine vs manual | identical ordering and values (< 1e-12) ✓ |
| B11 | validation bound Monte Carlo (200 proxy-noise runs) | **0 violations**, max err/bound = 0.34 ✓ |
| B12 | projective statistic's actual χ² law | mean stat = **22.03** under H_proj (χ²₂₂; not 276) — proves df bug; a₁=a₂=0.25 case: mean 18.08 ≈ 22·(1.125/1.375), indicating the true multiplier for the implemented (unnormalized) statistic is 1+a₁²+a₂², not the paper's c(a) (Note-3) |
| B13 | temperature identifiability | cold-branch φ flat in s (verified on the paper's φ form); verdicts correct for cold-only / constant-B / mixed data ✓ |

---

## C. Integration

- **Exports:** all 12 session-5 symbols listed in `__init__.py:41-46` import cleanly from `scent_matrix` (B14). Not re-exported at package level (module-level only, importable via submodule — tests do exactly that): `MIN_LEVELS_TO_DISTINGUISH_GATING`, `affine_regime_error_bound` (both in `linearity.__all__`), `temperature_identifiability_report`, `partial_R_identifiability`, `identifiability_report` (the last not in any `__all__`). LOW.
- **Suite:** 173 passed, 0 failed, 0 skipped (5.51s). New files contribute 20 tests (12 + 8); pre-existing suite unaffected.
- **IMPLEMENTATION_MAP.md (lines 112-122):** every symbol named in the new section exists (`BilinearUnification`, `readout_solvability`, `ambiguity_dimension`, `PerceptualBasis`, `required_molecules`, `partial_R_identifiability`, `VirtualCatalog.recommend_composition`, `conservative_group_caps`, `nearest_catalog_anchors`, `REFUTATION_MAP`, `cone_classification`, `enantiomer_misfit_bound`, `factorial_power`, `factorial_additivity_test`, `projective_residual_test`, `temperature_identifiability_report`; paper file exists). **One wrong cell:** line 120 documents "باقی‌مانده‌ی پروجکتیو χ²₂₇₆" — faithful to the buggy module, contradicts the paper's χ²₂₂ (propagates BUG-1).

## D. Test quality

**Real-property tests (good):** exact P recovery (1e-8), rank-failure raise, simplex closure (< 1e-9), power pins 32/16/126, cone masking-vs-emergent (genuinely outside cone), misfit bound 1.0/0.0, additivity simulation (additive world not rejected, +0.2 interaction rejected at p<0.01), temperature verdicts, allergen cap enforcement, degree obstruction (null-space readout True / generic False).

**Weaknesses found:**
1. `test_unification_perceptual.py:59,62` — **tautological branches**: `assert out2["solvable"] == (out2["lhs_target_is_zero"] or out2["target_in_range_GT"])` compares the module's output against the module's own flags, and line 54 recomputes the same lstsq consistency check the module performs. It pins the boolean *logic* but not the *mathematics* (a wrong `in_range` computation would pass). My B5b brute-force confirms the module is nonetheless correct. (MEDIUM-LOW)
2. `test_linearity.py:85` — pins `bad["df"] == 276`, i.e. asserts the **wrong** df (paper/test-fixture comment even says "24*23/2"); the behavioral part of the test would pass under the correct df=22, so the only df-content is the erroneous assertion. Part of BUG-1.
3. `test_fusion_is_additive_not_identical` (`test_unification_perceptual.py:71-78`) — name promises non-identity; only `fusion = S + 2E` is asserted. Vacuous w.r.t. its name. (LOW)
4. `test_validation_bound_scales_with_sigma_min` (117-127) — monotonicity only; never checks the bound is a valid upper bound (my B11 shows it is). (LOW)
5. `test_recommend_composition_and_anchors:155` — optimality baseline is the uniform composition's profile (= P.mean(axis=0)), i.e. "beats the SLSQP start point"; real LP optimality is not asserted (my B9 shows gap ≤ 3.4e-4). (LOW)
6. `allergen_constraints` is public API in `VirtualCatalog` but has **no test** (only `conservative_group_caps` and the caps path in `recommend_composition` are tested). (LOW)

---

## Bugs / findings by severity

| # | severity | finding | evidence |
|---|---|---|---|
| BUG-1 | **HIGH** (math fidelity + statistical impact) | `projective_residual_test` uses df = m(m−1)/2 = 276 (m=24) instead of the paper's χ²₂₂ (df = m−2 = 22; residual lives in the 22-dim complement of span{P̂m̂₁,P̂m̂₂}). Module 95% critical becomes 315.7 vs paper's 33.92; borderline emergent effects (e.g. stat=60 → p=2.2e-5 vs ≈1) will go undetected — the test becomes near-unable to reject H_proj, inverting the purpose stated in session-4 item 3. Wrong in: module formula + docstring contradiction, test pin, module header, IMPLEMENTATION_MAP row. | `linearity.py:111` vs its own docstring `linearity.py:98` ("d = 22 for m = 24"); paper lines 140/163; SESSION4_REPORT lines 39/51; `test_linearity.py:85`; `docs/IMPLEMENTATION_MAP.md:120`; my derivation + B12 (mean stat 22.03) |
| BUG-2 | LOW | `recommend_composition`: SLSQP up to ~3.4e-4 suboptimal vs the exact LP vertex (fallback only fires on `res.success=False`); `allergen_caps={}` treated as unconstrained by the constraint builder (`if allergen_caps:`) but excluded from the fallback (`is None`) — inconsistent edge; success path renormalizes x/x.sum() which can marginally perturb cap satisfaction. | `perceptual_basis.py:156,161,170-177`; B9 |
| NOTE-3 | MEDIUM (paper-level; module is faithful) | The c(a) factor `1+a₁²+a₂²+(1−a₁−a₂)²` is implemented verbatim from the paper, but simulation at a₁=a₂=0.25 (mean stat 18.08 ≈ 22·(1.125/1.375)) shows the implemented *unnormalized* statistic's multiplier is `1+a₁²+a₂²`; the extra term presumably belongs to a simplex-mass-normalized variant of m̂₁₂. Module–paper fidelity holds; flag for the theorem's author. | `linearity.py:109`; paper line 140; B12 |
| NOTE-4 | LOW | REFUTATION_MAP is two-valued; the paper's "—" cell (dose-dependent intensity × H_proj) is encoded as False ("does not refute"). Defensible but the encoding convention is undocumented. | `linearity.py:34`; paper table line 131 |
| NOTE-5 | LOW | Paper Thm 2.1's corollary "F invertible ∧ A full column rank ⇒ w=0" is imprecise (needs full row rank / w∈col(A)); tall A admits nontrivial vanishing readouts — the new test constructs one. Module correctly implements only the vanishing conditions. | paper lines 27; `unification.py:76-88` |
| NOTE-6 | LOW | Five session-5 symbols not re-exported from package `__init__` (incl. two that are in `linearity.__all__`); `identifiability_report` in no `__all__`; `allergen_constraints` untested. | `__init__.py:41-46`; B14; grep |
| NOTE-7 | cosmetic | Stray Chinese comment fragment `作用于 x = H w` at `perceptual_basis.py:134`; mixed tolerances in `unification.py` (1e-9 vs np.allclose default); `factorial_additivity_test` returns half-contrast labeled "contrast" and hardcodes ρ=0 (documented). | as cited |

---

## Final verdict

**INTEGRATION-ISSUES**

Everything else in the batch is faithful and numerically exact: §2 (both branches of the h₀-solvability theorem verified against brute force, 0/1200 mismatches), §5 (OLS + rank gate, linear simplex closure, validation bound holding in Monte Carlo, n=⌈σ²G/η²⌉, conservative allergen polyhedron, correct LP/cosine recommendation), §6 (refutation map cell-by-cell, cone lemma vs NNLS, exact enantiomer misfit, power 32/16/126), and §3.3 semantics (cold-only ⇒ s unidentifiable; constant B ⇒ product only; raw-score caveat). The single blocking defect is **BUG-1: the projective-residual χ² degrees of freedom (276 instead of the paper's 22)** — one line in `linearity.py`, plus its echoes in one test assertion and one IMPLEMENTATION_MAP cell. Fix `df = m − rank(B)` (normally m−2 = 22), update `test_linearity.py:85` to `df == 22`, and correct the map row; the module docstring's own parenthetical already states the right number.
