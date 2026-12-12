# Revision Verification — پیوست بازنگری ۲۰۲۶-۱۱-۰۹ (ب-۱ … ب-۴)

**Auditor:** read-only verification pass, 2026-11-08/09.
**Scope:** `docs/01_ARCHITECTURE.md` appendix «پیوست بازنگری ۲۰۲۶-۱۱-۰۹» (lines 1535–1578) vs. the implemented revision; all mathematics re-derived independently (by hand and numerically); no file outside this report was modified.

**Bottom line: REVISION-VERIFIED.** All four addendum items are implemented exactly as specified; every formula was re-derived and reproduced numerically. Four minor issues found (one documentation-level unit gap, three cosmetic) — none contradicts the addendum or breaks behavior.

| Item | Verdict |
|---|---|
| ب-۱ — one temperature path + monotonicity guard | **CONFIRMED** |
| ب-۲ — conditional trauma model selection | **CONFIRMED** |
| ب-۳ — identifiability of M / raw-score calibration | **CONFIRMED** |
| ب-۴ — D2 temperature-model test | **CONFIRMED** (one Kelvin-documentation caveat) |
| Regression: 134/134 tests pass, demo prints §7.3 reference numbers | **CONFIRMED** |
| `docs/IMPLEMENTATION_MAP.md` revision table | **CONFIRMED** (one stale count) |

---

## ب-۱ — Exactly one temperature path (finding RY-5) — CONFIRMED

### 1. `synthesis_equation` modes — `src/scent_matrix/context.py:195-220`
- `mode="compensated"` → `masked @ phys.adjust_need(u, T, B)` (context.py:217-218): raw `A`, need divided by the scaling — the §8.4 boxed form.
- `mode="perceived"` → `(masked * c[None,:]) @ u` (context.py:219-220): catalog scaled, need raw — the §7.3 form.
- `"both"` **and any other invalid value** raise `ValueError` whose message cites "finding RY-5 — architecture §8.4 revision" (context.py:210-214); raised before any computation. Verified at runtime for `"both"` and `"bogus"`.
- Neutral reference case: `T=25, B=1, k=[0.02,−0.03]` → `T_eff=T_ref`, scaling ≡ 1, so both modes reduce to `A u = [0.72, 0.92]` — the doc's §7.3 numbers exactly (verified numerically; pinned by `tests/test_design_review.py:48-49` and `tests/test_context.py:76-82`).
- Perceived ≠ compensated at `T=40`: `[0.7796, 0.7291]` vs `[0.7568, 1.2773]` — genuinely different re-weightings (test_design_review.py:50-52).

### 2. Pipeline wiring — `src/scent_matrix/pipeline.py:80-84, 131-136, 176-187`
- Field `temperature_mode: str = "perceived"` — the addendum's designated default (pipeline.py:84).
- Steps 5+6 are mutually exclusive branches (pipeline.py:179-184): `compensated` → `u_adjusted = phys.adjust_need(...)` and `A_T = raw A`; else (`perceived`) → `u_adjusted = u` and `A_T = self._temperature_matrix(T_env)`. Trace keys `temperature_mode`, `step5_u_adjusted`, `step6_AT` (pipeline.py:185-187).
- **No remaining double-application path.** A usage audit of the whole tree: `adjust_need` is called only at context.py:218 (compensated branch of `synthesis_equation`) and pipeline.py:180 (compensated branch); `_temperature_matrix` (the only `evaporation` consumer in the chain, pipeline.py:92-96) only at pipeline.py:184 (perceived branch). `TemperatureOperator.apply_to_vector` (temperature.py:88) has no production callers. `calibrate()` (pipeline.py:287+) goes through `run()`, so it inherits the one-path rule. Verified at runtime via trace: perceived run has catalog scaled / need untouched; compensated run has catalog raw / need touched.
- Invalid mode raises **before any work**: the check is the first statement of `run()` (pipeline.py:131-136), before step 1-2 normalization; message cites RY-5. Verified with `temperature_mode="both"`.

### 3. Monotonicity guard — `context.py:81-98`
- `monotonicity_factor(B) = 1 + synergy*(B−1)` (context.py:86); `check_monotonicity` = factor > 0 (strict, matching the addendum's "1 + s(B−1) > 0"; factor == 0 counts as violation); `scaling()` warns with the factor value and RY-5 reference (context.py:91-98). Example s=2, B=0.4 → factor −0.2, warning emitted — verified (`tests/test_design_review.py:89-96`).
- **Math check (re-derived):** for T > T_ref, `T_eff = T + s(B−1)(T−T_ref)` gives `ln g_i = k_i(1+c)·(T−T_ref)` with `c = s(B−1)`, so the hot-branch slope of ln g_i is `k_i(1+c)`; if `1+c < 0` every slope's sign flips (heat-boost becomes heat-damp). Confirmed numerically: finite difference of ln scaling at the s=2, B=0.4 hinge gives −0.004000 = k·(1+c) = 0.02·(−0.2) to 6 decimals.

### 4. Backward compatibility
- Only `tests/test_design_review.py` is new (16 tests; 118 pre-revision → 134, nothing dropped — matches the earlier audits' counts). No existing test file was edited (mtimes: all other tests predate the revision window).
- Which existing tests changed **meaning**: `tests/test_pipeline.py` still passes unchanged, but pre-revision the chain applied *both* step 5 (compensation, old `pipeline.py:136-137` per `results/verification/AGENT_C_REPORT.md`) and step 6 (catalog scaling) — the exact refuted design. Post-revision, under the new default `perceived`: `step5_u_adjusted` is the identity, and `custom_formulation` is the raw normalized need. Tests that run at `T_env=25` (scaling ≡ 1, both modes coincide) are unaffected in substance; `test_temperature_step_changes_catalog` asserts step6 scaling — equally true before/after; `test_step13_calibrate_recovers_alpha` now calibrates α through the perceived-mode score (u_eff = u + L t) instead of the compensated one — the assertion is mode-agnostic and still passes. `tests/test_context.py::test_synthesis_equation` calls `synthesis_equation` without a mode → new default `"compensated"`; with k=0 at T=25,B=1 it still reduces to [0.72, 0.92], so its meaning is unchanged.
- Default consistency: pipeline default `perceived` (per addendum) vs `synthesis_equation` default `compensated` (the §8.4 boxed form the function documents). This asymmetry matches the addendum's text (the «پیش‌فرض» tag sits on the chain's perceived mode) — noted as intentional, not a defect.

---

## ب-۲ — Conditional trauma model selection (finding RY-3) — CONFIRMED

Module `src/scent_matrix/conditional.py` (new).

### 1. Kronecker ⟺ rank ≤ 1 — `conditional.py:52-54, 95-102`
D = cψᵀ has rank ≤ 1; conversely rank ≤ 1 ⟺ D factors as cψᵀ. `kroncker_factors` returns `(u[:,0]·√s₀, v₀·√s₀)` so `outer(c,ψ) = u s vᵀ = D` exactly when rank ≤ 1. Roundtrip verified on 5 random rank-1 tables (including negative entries) and the zero table. Generic random 3×2 tables correctly rejected (`tests/test_design_review.py:101-110`).

### 2. Double-difference interaction test — `conditional.py:56-66`
Additive `D_{ia} = α_i + β_a` ⟺ `D_{ia} − D_{ib} − D_{ja} + D_{jb} = 0` ∀i,j,a,b. (⇒ trivial; ⇇ fix j\*,b\*, set β_a = D_{j\*,a}, α_i = D_{i,b\*} − D_{j\*,b\*}.) The brute-force loop implements exactly this with tol=1e-9; verified on a pure α_i+β_a table (no interaction) and a genuinely interacting table (interaction detected; `interaction_dimension` = (m−1)(q−1) = 2, conditional.py:68-72).

### 3. Gating characterization — `conditional.py:74-93` (derived independently)
**Derivation.** `D = 1·d1ᵀ + g·d2ᵀ` ⟺ column a satisfies `D[:,a] = d1[a]·1 + d2[a]·g ∈ span{1, g}` for every a ⟺ col(D) ⊆ col([1, g]) ⟺ rank([1, g | D]) = rank([1, g]) — exactly the augmented-rank test implemented (conditional.py:91-93). This is the right characterization. Corollaries, both confirmed numerically:
- If 1 ⊥̸ g are independent, `D = [1 g]·[d1; d2]` with full-column-rank [1 g], so **rank D = rank[d1 d2]** (verified: 2 = 2; pinned in test_design_review.py:129).
- A rank-1 mask cψᵀ is gating ⟺ c ∈ span(1, g) (take any a with ψ_a ≠ 0: cψ_a ∈ span(1,g) ⟺ c ∈ span(1,g)). Verified in both directions: c = 0.3·1 + 0.7·g (in span, non-constant) → gating True; a generic c with span-residual 0.51 → gating False.
- **m < 3 ⇒ None** (conditional.py:81-83, `MIN_LEVELS_TO_DISTINGUISH = 3`): with m = 2 and g ∦ 1, span(1,g) = ℝ², so *every* 2-level table passes the span test (verified on an arbitrary table) — the test would be vacuous, hence returning None is the correct behavior, and matches the addendum's "با m=2 تمایز گیتینگ/کرونکر ناممکن است".

### 4. `choose_conditional_model` cost model — `conditional.py:105-139`
Costs (conditional.py:121-125): `static = q + L(π1+π2)`, `kronecker = (m+q−1) + L·π2`, `full = m·q` — a static mask (q weights) misfits both conditional classes; a Kronecker mask (m+q−1 params, one scale freedom) represents static users too (1⊗d is rank ≤ 1) and misfits only full-interaction users; full misfits nobody. 

**Threshold algebra (mine, exact):**
- Kronecker beats static ⟺ (m+q−1) + Lπ₂ < q + L(π₁+π₂) ⟺ m−1 < Lπ₁ ⟺ **π₁ > (m−1)/L**.
- Full beats Kronecker ⟺ mq < (m+q−1) + Lπ₂ ⟺ mq−m−q+1 < Lπ₂ ⟺ (m−1)(q−1) < Lπ₂ ⟺ **π₂ > (m−1)(q−1)/L**.

Both thresholds are returned verbatim (conditional.py:127-130) and I swept an 80601-point (π₁,π₂) grid at m=3, q=4, L=10: full-beats-kronecker matched the threshold on **all** points; kronecker-beats-static matched everywhere except 53 points lying exactly on the tie line π₁ = 0.2, where the costs are *exactly equal* (last-ulp float noise, not a logic error — at exact equality neither "beats").
- **argmin handles mixed cases:** e.g. π₁=0, π₂=0.9 → costs {static 13, kronecker 15, full 12} → decision "full", even though Kronecker does *not* beat static (π₁ = 0 ≤ 0.2). The decision is a true 3-way argmin over the cost dict, not a chained threshold rule — 82 such grid cases all resolve sensibly (test_design_review.py:136-147 pins the three regimes).
- Extras are consistent: `wasted_dimensions_per_user_uniform = (1−π₁−π₂)(m−1)` (a static-only user under Kronecker-for-all pays m+q−1 instead of q), and `selector_tradeoff = (1−π₁−π₂)(m−1) + π₂(L−(m−1)(q−1)) − σ_s` — I re-derived P_K − P_sel = (1−π₁)q̂-expansion … = exactly this expression (it matches the Sophia report's P_K−P_sel formula with π = π₁+π₂). `L ≤ 0` rejected (conditional.py:117-118).

---

## ب-۳ — Identifiability of calibration (findings RY-17/RY-5/ML-3) — CONFIRMED

`src/scent_matrix/chembio.py:157-195` (new) + `calibration.py:42-49` (docstring caveat).

### 1. Requirements — `identifiability_requirements` (chembio.py:157-174)
- Vector readouts y_i = M h_i: unique ⟺ rank[h₁..h_r] = p → minimum **p** independent states (verified constructively: with H full rank, M = Y H⁻¹ recovers the true M exactly).
- Scalar readouts y_i = f_iᵀM h_i: minimum **kp** observations, unique ⟺ span{f_i h_iᵀ} = ℝ^{k×p} (each observation is one linear equation on the kp entries of M; rank-one outers f hᵀ do span the space generically).
- Readout through Gᵀ: additionally **rank G = k** (chembio.py:171, 182-189: `is_M_identified` requires rank H = p and, when G is given, rank G = G.shape[0] = k, i.e. full row rank). Verified: full-rank H accepted; rank-deficient H rejected; row-duplicated G (rank 2 < 4 rows) rejected.
- Single state: `{M : M h₀ = v}` is an affine family of dimension **k(p−1)** (kernel of M ↦ M h₀ has dim kp − k = k(p−1)) — `single_state_ambiguity_dimension` (chembio.py:193-195). Verified constructively: perturbing M by N with N h₀ = 0 (N ← N − (Nh₀ᵀ/h₀ᵀh₀)h₀ᵀ) leaves every observation M h₀ unchanged while M changes.

### 2. Cosine caveat — `calibration.py:42-49` + `test_design_review.py:180-194`
The demonstration is genuine: a uniform k-shift δ turns g = exp(k·ΔT) into g′ = exp((k+δ)ΔT) = α·g with the single factor α = exp(δΔT) (verified: α identical for both entries; A·diag(g′) = α·A·diag(g) exactly). Hence every catalog row keeps its direction → cosine(u, row) unchanged, while raw scores scale by α ≠ 1 (verified: cosines allclose-equal, raw scores differ, ratio = α exactly). So a cosine-based loss has zero sensitivity along the uniform-k direction (only differences k_i − k_j are visible — nothing when all k_j equal), while a raw-score loss is sensitive. The docstring caveat in `GradientDescentCalibrator` states exactly this. Note the addendum's design decision ("calibrate on raw scores, not cosine") is enforced as documentation + demonstration test, not by restricting the objective — acceptable, since the calibrator takes an arbitrary user objective.

---

## ب-۴ — The D2 temperature-model test (finding ML-4/RY-5) — CONFIRMED (one caveat)

`src/scent_matrix/temperature.py:134-200` (new).

### 1. D2 formulas — re-derived
- **Within one branch:** ℓ(T) = ln c_a + k_seg(T − T_a) is affine in T ⇒ D2 = ℓ(T+h) − 2ℓ(T) + ℓ(T−h) = 0 exactly. Verified: −2.1e−16 on the shipped model (test_design_review.py:199-203).
- **At a breakpoint:** for piecewise log-linear ℓ with slope k₁ below T_ref and k₂ above, taking T = T_ref: ℓ(T−h) = ℓ(T_ref) − k₁h, ℓ(T) = ℓ(T_ref), ℓ(T+h) = ℓ(T_ref) + k₂h ⇒ **D2 = (k₂ − k₁)·h**. For `ExponentialEvaporation` anchors (arbitrary segment slopes) this is what the code produces: measured D2 = −0.04059242 = (ln(1.8/1.5)/15 − ln(1.5)/20)·5 to 8 decimals (test `test_second_difference_nonzero_at_breakpoint`). The addendum's **D2 = k·c·h with c = s(B−1)** is the special case of the *W_phys* hinge, where the slope jumps from k (cold branch, T_eff = T) to k(1+c) (hot branch) — verified directly on `PhysicalOperator`'s own hinge: D2 = 0.03000000 = k·c·h exactly (k=0.03, s=0.5, B=1.4). The docstring's `piecewise_breakpoint_signature: "D2 = k·c·h at T = T_ref"` (temperature.py:199) is therefore correct under the W_phys reading; the general piecewise statement is D2 = (slope-jump)·h.
- **Arrhenius:** for ℓ = −(E/R)/T,
  1/(T+h) + 1/(T−h) = 2T/(T²−h²) ⇒ [1/(T+h) − 2/T + 1/(T−h)] = 2T/(T²−h²) − 2/T = 2h²/(T(T²−h²)),
  so **D2 = −(E/R)·2h²/(T(T²−h²))** — exactly the addendum and `arrhenius_second_difference` (temperature.py:152-158). Verified three ways (numeric triple vs code vs closed form agree to 8 decimals; nonzero for E/R > 0, T > h > 0; test pins the formula).

### 2. `select_temperature_model` — `temperature.py:161-200`
- Validates exactly three equally-spaced temperatures (temperature.py:177-178; test pins rejection of [30,36,40]).
- Three regimes: log-linear (|D2| ≤ floor), arrhenius (D2 matches the closed form; E/R recovered by inverting the formula at the center — exact recovery on self-consistent data, e.g. E/R = 6000.00000000002), step-change. All three classifications verified (test_design_review.py:222-237).
- **Step-change false positives:** criterion `max(half-gaps) > 10·floor AND max > 5·(min+floor)`. For smooth Arrhenius data the two half-gaps are near-equal (at T≈35, h=5, E/R=6000: 28.57 vs 21.43, ratio 1.33 ≪ 5) — correctly not step-change. Stress sweep over E/R ∈ {600, 6000, 60000}, T ∈ {35, 300, 308}, h ∈ {0.5, 5, 15}: **0/63 misclassifications**.
- **Kelvin/unit caveat (Issue 1 below):** the *verdict* is unit-safe (D2 and half-gaps are differences of ℓ values only — verified: 0 verdict flips over 2000 random relabelled triples; piecewise-log-linear D2 is shift-invariant, confirmed numerically). But the fitted **E_over_R_fit uses T as absolute temperature**: feeding the same physical Arrhenius curve labelled in °C (the codebase's convention: anchors 25–60 °C, `T_env` in °C) instead of Kelvin yields E/R ≈ 8.6 instead of 6000. Neither the docstring nor the tests note this; the test uses T = [30, 35, 40] (unit-agnostic math, physically 30–40 K) while the formula test uses T = 300 K. Judgement: mixing is *unsound for the E/R magnitude only*; the docstring (and ideally the test) should state that the Arrhenius branch assumes absolute (Kelvin) temperatures, or convert internally.

---

## Regression & docs

- **Test suite:** `tools/venv/Scripts/python -m pytest tests -q` → **134 passed** in 4.86 s (118 pre-revision + 16 new in `tests/test_design_review.py`; nothing skipped/dropped).
- **Demo** (`scripts/demo.py`): prints the §7.3 reference numbers `25C: S = [0.72 0.92]`, `5C: S = [0.504 0.944]`, winner B both; the 13-step chain runs under the new default (trace includes `temperature_mode`); ranking/explanations/warnings all work.
- **Untouched modules unchanged:** every other module (`cost, coupling, cql_export, cross_modal, feature_matrix, genetics, integration, interpret, manifold, projection, psychometrics, robustness, scoring, spaces, spectral, tensor_layer`) and every other test file predate the revision window (file mtimes 00:04–01:10 vs. the revision's 14:41–14:47) and pass unchanged. `__init__.py` exports the new `ConditionalTraumaTable`, `choose_conditional_model` (line 28).
- **`docs/IMPLEMENTATION_MAP.md` revision table (lines 78-88):** every row matches the code — `synthesis_equation(mode=…)`/`OperatorChain.temperature_mode` (context.py:195, pipeline.py:84), `check_monotonicity`/`monotonicity_factor` (context.py:81-89), `ConditionalTraumaTable` (conditional.py:35+), `choose_conditional_model` (conditional.py:105+), `identifiability_requirements`/`is_M_identified`/`single_state_ambiguity_dimension` (chembio.py:157/177/193), the calibration.py docstring caveat, and `second_difference`/`arrhenius_second_difference`/`select_temperature_model` (temperature.py:143/152/161) — file names and function names all correct, and the quoted formulas (k·c·h, −(E/R)·2h²/(T(T²−h²)), thresholds (m−1)/L and (m−1)(q−1)/L, 1+s(B−1), k(p−1)) match the code constants verbatim.

## Issues found

| # | Severity | Location | Issue |
|---|---|---|---|
| 1 | **Low** (documentation/API) | `temperature.py:152-200` | Arrhenius branch of `select_temperature_model` / `arrhenius_second_difference` requires *absolute* (Kelvin) temperature, but neither docstring nor tests say so, while the codebase convention is °C. Verdicts are unaffected (unit-safe), only `E_over_R_fit` is (a °C-labelled fit returned 8.6 vs 6000). Recommend a docstring note or internal conversion. |
| 2 | Trivial (doc) | `docs/IMPLEMENTATION_MAP.md:65` | Run-command comment says "# 118 tests"; actual is now 134. |
| 3 | Trivial (naming) | `conditional.py:95` | Function misspelled `kroncker_factors` (→ `kronecker_factors`); consistent between code and tests, purely cosmetic. |
| 4 | Trivial (dead param) | `conditional.py:52-54` | `is_kronecker(tol)` accepts `tol` but ignores it (`matrix_rank` default tolerance used). |
| 5 | Observation | `context.py:91-98` | The monotonicity guard tests only B, so the warning fires even on the cold branch (T ≤ T_ref) where B never enters `T_eff` and no reversal can manifest. Conservative, not wrong; the addendum only demands a warning. |

No functional bugs: no incorrect formula, no double-application path, no missing addendum requirement.

## Final verdict

**REVISION-VERIFIED** — the implementation matches the addendum ب-۱…ب-۴ exactly; all mathematics independently confirmed; 134/134 tests green; the five findings above are minor (one documentation gap, four cosmetic) and do not require re-opening the design.
