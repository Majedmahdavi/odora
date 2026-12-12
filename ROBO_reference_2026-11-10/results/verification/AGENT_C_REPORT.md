# Agent C — Verification Audit Report
**Target:** Scent-Matrix Synthesis mathematical engine vs `docs/01_ARCHITECTURE.md`
**Auditor mode:** read-only (no source/test files modified; only this report written)
**Audit date:** 2026-11-09, 00:04–00:25 (repo time)
**Audited state:** 22 modules in `src/scent_matrix/` (incl. `__init__.py`), 16 test files + `conftest.py`, `scripts/demo.py`, `docs/IMPLEMENTATION_MAP.md` (version updated 00:18 — *during* this audit; see §Concurrency note)

---

## 1. Verdict

**COMPLETE-WITH-MINOR-GAPS.**

Every section of Part 1 (§1–§16), every code-relevant section of Part 2 (§1–§20), all 30 rows of the §13 comprehensive symbol table, all 13 steps of the §14 pipeline, and all 10 ADRs of the appendix have a concrete realization in code, and the load-bearing numeric examples of the document (§2.3 matrix, §7.3 worked example incl. the corrected 0.504, c_hot/c_cold vectors, §9.2 [40,37]→[40,57], §12.4 qualitative table verbatim, §12.2 z-formula, §8.4 soap mask) are asserted with their exact doc values in the test suite — not merely "covered by analogy". The doc's seven open problems (§15) each have a reasonable, tested realization (kernel trick, Kronecker token, cost function, genetics, CQL export, CP/Tucker, parameter estimation via GD/kernel-ridge/Isomap-ridge). The gaps that remain are minor and mostly at the edges: one tautological branch inside `detect_collisions` (the §4.4 "near eigenvalues" criterion), one vacuous test (`test_surjective_but_not_injective_allowed`), step 3 of the pipeline not actually wiring M_S/M_B embeddings into the chain, step 13 being a string hook rather than an invoked calibrator, and a few informational-level semantic choices. Test suite: **114 tests, 114 passed** at final verification (2.9 s); the demo runs and prints the doc's reference numbers.

---

## 2. Coverage Matrix

Status legend: IMPL = implemented, T = tested. File paths relative to `E:\ROBO\`.

### Part 1 — Mathematical Engine

| Doc section | Status | Implementation (file:lines) | Test(s) |
|---|---|---|---|
| §1.1–1.2 feature space R^N, every question a dimension | IMPL+T | `src/scent_matrix/spaces.py:41-113` (`FeatureSpace`) | `test_spaces.py::test_space_dimension_and_basis` |
| §1.3 values in [0,1] (base rule) | IMPL+T | `spaces.py:18-30` (`minmax_normalize`), `feature_matrix.py:57-59` (`check_normalized`) | `test_spaces.py`, `test_feature_matrix.py::test_out_of_range_values_flagged` |
| §2.1–2.3 matrix A, construction rules, semantic example | IMPL+T (exact §2.3 numbers [[0.9,0.2],[0.3,0.8],[0.5,0.5]]) | `feature_matrix.py:18-55` | `test_feature_matrix.py::test_semantic_example_2_3` |
| §2.4 injectivity / no linear dependence | IMPL+T | `feature_matrix.py:62-98` (`check_injectivity`: rank, cond(AᵀA), duplicate cols/rows) | `test_feature_matrix.py::test_injective_catalog_passes`, `::test_linear_dependence_detected` |
| §3.1 preference vector u = "ideal perfume" | IMPL | `scoring.py:15-28` (V parameter; concept documented) | via scoring tests |
| §3.2 S = A Vᵀ, scale-invariance of formula | IMPL+T | `scoring.py:15-28` (`score`), `:54-58` (`rank`) | `test_scoring_projection.py::test_basic_scoring_shape`, `::test_formula_invariant_to_dimension_growth` (m=2,5,50) |
| §3.3 cosine over euclidean (direction > magnitude); euclidean kept only for §3.4 + cost | IMPL+T | `scoring.py:31-43` (`cosine_similarity`), `:46-51` (`euclidean_distance`, docstring states the two sanctioned uses) | `test_scoring_projection.py::test_cosine_sees_ratios_not_magnitude`, `::test_cosine_orthogonal_zero` |
| §3.4 P = A(AᵀA)⁻¹Aᵀ, nearest achievable, injectivity precondition | IMPL+T | `projection.py:16-32` (+ridge §12.1 guard), `:35-38`, `:41-55` | `test_scoring_projection.py::test_projection_matrix_idempotent_and_symmetric`, `::test_projection_sympy_paper_check` (symbolic P²=P), `::test_projection_maps_onto_column_space` (residual ⊥ columns), `test_robustness_genetics.py::test_ridge_saves_singular_projection` |
| §4.1 SVD A = UΣVᵀ, roles of U/Σ/Vᵀ | IMPL+T | `spectral.py:20-51` (`SpectralEngine`, `eigen_perfumes`, `singular_values`, `concept_coordinates`, `variance_explained`) | `test_spectral.py::test_svd_reconstruction`, `::test_eigen_perfumes_orthonormal` |
| §4.2 eigenvector = pure concept, eigenvalue = power | IMPL+T | `spectral.py:47-63` (`variance_explained`, `covariance_eigen`; symmetric ⇒ orthogonal, λ=σ²) | `test_spectral.py::test_covariance_eigenvectors_orthogonal_and_match_sigma_squared` |
| §4.3 rank-k / PCA / noise robustness ("work with A_k") | IMPL+T | `spectral.py:66-80` (`rank_k`, `optimal_k`, `denoise`) | `test_spectral.py::test_rank_k_is_best_low_rank_approximation` (Eckart–Young), `::test_rank_k_denoises_contradictory_answers` |
| §4.4 collision avoidance (identical perfumes → ask data team) | IMPL+T (**one tautological branch**, see Gap G1) | `spectral.py:83-114` (`detect_collisions`); surfaced as pipeline warning `pipeline.py:90-100` | `test_spectral.py::test_collision_detection_identical_perfumes`, `test_pipeline.py::test_collision_warning_surfaced` |
| §4.5 matrix completion (Netflix logic) | IMPL+T | `spectral.py:117-151` (`complete`, `matrix_completion`) | `test_spectral.py::test_matrix_completion_fills_missing` (known entries untouched, <0.35 rel. error) |
| §5.1 y = Lx linear operator | IMPL+T | `cross_modal.py:26-38` (`CrossModalMap`) | `test_cross_modal.py::test_linear_map_applies` |
| §5.2 non-linearity critique → kernel trick / Hilbert space (open RY-1) | IMPL+T | `cross_modal.py:41-62` (`kernelized`, RBF kernel ridge), `:143-149` (`kernel_cross_modal_map`) | `test_cross_modal.py::test_kernelized_map_beats_linear_on_nonlinear_data` |
| §5.3 M_S (N×2), embedding | IMPL+T (N×2 enforced) | `cross_modal.py:92-108` (`SensoryEmbedding`) | `test_cross_modal.py::test_sensory_embedding_ms_shape`, `::test_embedding_matrix_shape_enforced` |
| §5.4 M_B + prior weight W (Bayesian prior, cold start) | IMPL+T | `cross_modal.py:111-125` (`MetabolicEmbedding`), `:128-140` (`PriorWeight`) | `test_cross_modal.py::test_metabolic_embedding_and_prior` |
| §5.5 surjective-not-injective, ker(L) = ambiguity region | IMPL+T (one weak test, Gap G2) | `cross_modal.py:65-89` (`kernel_space`, `ambiguity_dimension`, `is_surjective`, `diagnose`) | `test_cross_modal.py::test_noninjective_kernel_is_ambiguity_region` (strong), `::test_surjective_but_not_injective_allowed` (vacuous, Gap G2) |
| §6.1 direct sum of subspaces (Axler ch.5) | IMPL+T | `integration.py:21-64` (`DirectSumSpace`, `place`/`extract`/`block_diagonal`) | `test_integration.py::test_direct_sum_dimensions`, `::test_place_and_extract_roundtrip` |
| §6.2 path A: weighted vector summation w₁yC+w₂yB+w₃yP | IMPL+T | `integration.py:67-77` | `test_integration.py::test_vector_summation_path_a` |
| §6.3 path B: feature concatenation X_user (ML-preferred, ADR-3) | IMPL+T | `integration.py:80-84` | `test_integration.py::test_concatenation_path_b` |
| §7.2 temperature = operator A·diag(c), never matrix-per-temperature | IMPL+T (both writings asserted equal) | `temperature.py:66-94` (`TemperatureOperator.apply_to_matrix` = A⊙broadcast(c) = A@diag(c)) | `test_temperature.py::test_column_scaling_equals_hadamard_broadcast` |
| §7.3 reference worked example (S=[0.72,0.92]; A_cold=[[0.36,0.36],[0.16,0.96]]; S_cold=[0.504,0.944]; B wins both) | IMPL+T (all numbers exact; 0.504 per doc's own Vérification note) | `temperature.py:22-23` (C_HOT=[1.5,0.5], C_COLD=[0.4,1.2]), `:106-131` (`worked_example`) | `test_temperature.py::test_reference_worked_example_exact_numbers`, `::test_cold_reorders_score_composition` (longevity share >0.9), `::test_hot_vector_semantics` |
| §7.4 A(T) continuous, entries = evaporation functions (RY-6) | IMPL+T (piecewise-exponential, map justification #2) | `temperature.py:26-63` (`ExponentialEvaporation`), `:76-78` (`from_evaporation`) | `test_temperature.py::test_exponential_evaporation_continuous_AT` (anchors hit, continuity), `::test_operator_from_evaporation_model` |
| §7.5 penalty functions, negative entries (RY-2) | IMPL+T | `temperature.py:96-103` (`penalty_report`), negative c allowed | `test_temperature.py::test_penalty_classification`, `::test_penalty_drives_score_below_zero` |
| §7.6 tensor link (motivates §10) | IMPL | `tensor_layer.py:22-36` policy + operator path | `test_tensor.py::test_policy_continuous_vs_discrete` |
| §8.1 context vector C = [T_env, B_type, Ψ_trauma]ᵀ | IMPL+T | `context.py:33-52` (`ContextVector`, `ContextVector.normalized` §12.2) | `test_context.py::test_context_vector_concatenation`, `::test_context_normalization` |
| §8.2 W_phys = f(T,B), diagonal, nonlinear synergy (RY-5) | IMPL+T (parametric hinge+exp, map justification #4) | `context.py:55-85` (`PhysicalOperator.effective_temperature`, `scaling`, `matrix`) | `test_context.py::test_wphys_diagonal_and_synergy` |
| §8.3 psychological Hadamard mask (0.1 throttle / 0.0 removal) | IMPL+T | `context.py:103-142` (`PsychologicalMask`, `from_trauma_profile` validates [0,1]) | `test_context.py::test_mask_throttle_value` |
| §8.4 synthesis equation S = (A⊙M_Ψ)(W_phys u) + soap example | IMPL+T (compensation semantics = division, map justification #1) | `context.py:87-100` (`adjust_need`), `:176-181` (`synthesis_equation`) | `test_context.py::test_synthesis_equation` (reduces to [0.72,0.92]), `::test_soap_mask_kills_perfume_a`, `::test_adjusted_need_hot_environment_raises_longevity_search`, `test_journey.py::test_hospital_trauma_shapes_the_recommendation` |
| §8.5 trauma = null-space projector; physical transforms / psychological filters | IMPL+T (feature-space via associativity, map justification #3) | `context.py:145-173` (`NullSpaceProjector`, idempotent symmetric P) | `test_context.py::test_null_space_projector_filters_forbidden_direction` |
| §8.6 conditional trauma, Kronecker (open RY-3) | IMPL+T (token realization) | `context.py:184-195` (`conditional_mask_kronecker`) | `test_context.py::test_conditional_trauma_kronecker` |
| §8.7 genetics diagonal hard constraint (RY-12) | IMPL+T | `genetics.py:19-62` (`GeneticConstraint`, binary {0,1} enforced) | `test_robustness_genetics.py::test_genetic_constraint_hard_removal`, `::test_genetic_constraint_removes_containing_perfumes`, `::test_genetic_entries_must_be_binary` |
| §9.1 orthogonal subspaces V_Total = V_Phys ⊕ V_Psych | IMPL+T | `integration.py:50-64` + `coupling.py:104-151` | `test_integration.py::test_block_diagonal_zero_offdiagonal` |
| §9.2 coupling W_int [[1,0],[α,1]] / B_Phys [[1,α],[β,1]]; example α=0.5: [40,37]→[40,57] | IMPL+T (exact) | `coupling.py:31-64` (`CouplingMap.one_way`, `.two_way`, `reference_example`) | `test_coupling.py::test_one_way_coupling_reference_example`, `::test_two_way_block` |
| §9.3 F_total block-diagonal + golden rule (zero blocks = independence) | IMPL+T | `coupling.py:67-151` (`PhysicalBlock`, `PsychologicalBlock`, `GeneticBlock`, `FTotal`, `block_structure_isolation_check`) | `test_coupling.py::test_ftotal_block_diagonal_structure`, `::test_trauma_never_mixes_with_temperature` |
| §9.4 grand scheme Final Score = L(F_total x); S = A(F_total x) | IMPL+T (L inserted to fix doc's dimensional gap) | `coupling.py:154-162` (`grand_scheme`) | `test_coupling.py::test_grand_scheme_shapes` |
| §9.5 extensibility: genetics appends only a block | IMPL+T | `coupling.py:91-132` (optional `b_gen`) | `test_coupling.py::test_adding_genetics_only_appends_a_block` (old outputs byte-identical) |
| §9.6 ML correspondence (FC layer / masking / gating) | IMPL (docstring note) | `coupling.py:1-15` | — (informational, not formulaic) |
| §10.1–10.4 tensor policy, CP/Tucker (RY-4; §15.6 horizon) | IMPL+T | `tensor_layer.py:22-36` (`tensor_policy`), `:39-91` (`ContextTensor.cp/.tucker/.reconstruct_cp/.reconstruction_error_cp`) | `test_tensor.py` (all 4 tests; CP exact rank-2 recovery, Tucker shapes) |
| §11.1 formulation vector f_j | IMPL+T | `chembio.py:33-46` (`Formulation`) | `test_chembio.py::test_formulation_normalization` |
| §11.2 biological state h_user | IMPL+T | `chembio.py:49-61` (`BiologicalState`, `with_delta`) | `test_chembio.py::test_hormone_bridge_delta` |
| §11.3 affinity matrix, E = fᵀMh, QSPR | IMPL+T | `chembio.py:64-82` (`AffinityMatrix.score`) | `test_chembio.py::test_bilinear_form` |
| §11.4 psychological bridge Δh = TΨ (HPA/cortisol) | IMPL+T | `chembio.py:85-104` (`HormoneBridge`) | `test_chembio.py::test_hormone_bridge_delta` |
| §11.5 functional groups = rank reduction (ADR-5) | IMPL+T | `chembio.py:107-149` (`FUNCTIONAL_GROUPS`, `MOLECULE_GROUP_MAP`, `aggregate_to_functional_groups`) | `test_chembio.py::test_functional_group_aggregation_rank_reduction`, `::test_taxonomy_covers_reference_molecules`, `::test_unknown_molecule_rejected` |
| §11.6 mechanistic model (Buck & Axel) | IMPL (docstring citations) | `chembio.py:1-16` | — (scientific grounding, not formula) |
| §11.7 three-layer operator + latent space + manifold learning | IMPL+T (manifold module added 00:17 during audit) | `pipeline.py:24-30` (layer mapping), `manifold.py:22-69` (`paired_manifold_embedding` Isomap, `ChemPsychTranslator` ridge map = data-driven T) | `test_pipeline.py::test_three_layer_reading`, `test_chembio.py::test_three_layer_operator_flow`, `test_manifold_psychometrics.py::test_manifold_embedding_lowers_dimension`, `::test_translator_predicts_bio_from_psych` |
| §12.1 regularization / outliers (RY-15) | IMPL+T | `robustness.py:19-37` (`ridge_regularize`, `clip_outliers` raw-data-preserving, `huber_loss`), ridge option `projection.py:16-25` | `test_robustness_genetics.py::test_clip_outliers_never_edits_raw_data`, `::test_ridge_regularize_adds_lambda_identity`, `::test_huber_loss_quadratic_then_linear` |
| §12.2 z = (x−min)/(max−min) before any mixing | IMPL+T (registry form, DS-A2) | `spaces.py:18-30`, `robustness.py:40-56` (`Normalizer` + inverse), pipeline step 2 `pipeline.py:78-80,117-122` | `test_spaces.py::test_minmax_normalization_rule`, `::test_body_temp_must_not_crush_trauma_coefficient` (37 vs 0.2), `test_pipeline.py::test_normalization_inside_chain` |
| §12.3 three number sources: (1) empirical/physical (vapor pressure, α from data), (2) Likert/semantic differential, (3) prior literature | IMPL+T for (1)&(2); (3) is process, not code | (1) `temperature.py:26-63` (anchor rationale), `calibration.py:39-69` (α,β from data); (2) `psychometrics.py:18-35` (`likert_mean` with std, `semantic_differential`) | `test_manifold_psychometrics.py::test_likert_mean_normalized_with_std`, `::test_semantic_differential_anchors`, `test_cost_calibration.py::test_gd_recovers_true_alpha` |
| §12.4 qualitative→numeric mapping table (calm/energy/trauma rows verbatim) | IMPL+T (exact values 0.1/0.4/0.8, 0.9/0.2/0.1, 0.7/0.0/0.5) | `psychometrics.py:38-59` (`QUALITATIVE_MAPPING`, `qualitative_matrix`) | `test_manifold_psychometrics.py::test_qualitative_matrix_matches_doc_table` |
| §12.5 team mandates: injectivity / sparsity / modularity / interpretability; weights-as-IP | IMPL+T (IP is organizational) | `feature_matrix.py:62-98`; `coupling.py:142-151` (isolation check); one class per block (`coupling.py:67-101`, Code-Lead mandate); `interpret.py:16-43` (`explain_score`, `explain_ranking`) | `test_interpret_cql.py::test_score_decomposition_sums_to_total` (0.72 decomposed), `::test_explanation_names_features`, `::test_ranking_explains_top_pick` |
| §13 comprehensive symbol table (30 rows) | IMPL+T — see §2.1 below | see below | see below |
| §14 13-step pipeline | IMPL+T — see §2.2 below | `pipeline.py:103-219` | `test_pipeline.py` (10 tests) |
| §15 open problems 1–7 | all have realizations — see §2.3 | — | — |
| §16 scientific references | IMPL (docstring citations: Strang, Axler, Spence, Fialová, Buck & Axel across modules) | e.g. `spectral.py:1-9`, `cross_modal.py:1-11`, `chembio.py:1-16` | — |

### 2.1 §13 symbol table — row-by-row (all 30 rows)

| Symbol | Implementation | Test |
|---|---|---|
| F = R^N | `spaces.py:41-113` `FeatureSpace` | test_spaces |
| A | `feature_matrix.py:18-102` | test_feature_matrix |
| V / u | `scoring.py:15-28` (query vector parameter) | test_scoring |
| S | `scoring.score`, `pipeline.PipelineResult.S` | test_scoring, test_pipeline |
| U, Σ, Vᵀ | `spectral.py:29-45` (`U/s/Vt`) | test_spectral |
| A_k | `spectral.py:66-70` `rank_k` | test_spectral |
| L / T cross-modal | `cross_modal.py:26-38` `CrossModalMap` | test_cross_modal |
| M_S (N×2) | `cross_modal.py:92-108` `SensoryEmbedding` | test_cross_modal |
| M_B | `cross_modal.py:111-125` `MetabolicEmbedding` | test_cross_modal |
| W (prior, m×total on X_user) | `cross_modal.py:128-140` `PriorWeight` (+ `integration.feature_concatenation` builds X_user) | test_cross_modal (W as bend), test_integration |
| X_user | `integration.py:80-84` | test_integration |
| c(T) | `temperature.py:66-78` + `ExponentialEvaporation` | test_temperature |
| diag(c) | `temperature.py:80-86` (A@diag(c) equivalence asserted) | test_temperature |
| A(T) | `ExponentialEvaporation.__call__`, `pipeline._temperature_matrix:83-87` | test_temperature, test_pipeline |
| C | `context.py:33-52` `ContextVector` | test_context |
| W_phys | `context.py:55-100` `PhysicalOperator` | test_context |
| M_Ψ | `context.py:103-142` `PsychologicalMask` (m-vector broadcast or full n×m) | test_context |
| P_Ψ | `context.py:145-173` `NullSpaceProjector` | test_context |
| x_phys = [T_e,T_b] | `coupling.py:49-54` (input contract) | test_coupling |
| W_int (lower-triangular) | `coupling.py:39-42` `one_way` | test_coupling |
| B_Phys ([[1,α],[β,1]]) | `coupling.py:44-47`, `PhysicalBlock:67-75` | test_coupling |
| F_total | `coupling.py:104-151` `FTotal` | test_coupling |
| L final | `coupling.grand_scheme` L_final parameter `:154-162` | test_coupling |
| P (projection n×n) | `projection.py:16-32` | test_scoring_projection |
| f_j | `chembio.py:33-46` `Formulation` | test_chembio |
| h_user | `chembio.py:49-61` `BiologicalState` | test_chembio |
| M (affinity, QSPR) | `chembio.py:64-82` `AffinityMatrix` | test_chembio |
| T (hormone bridge) | `chembio.py:85-104` `HormoneBridge` (+ data-driven variant `manifold.py:67-69`) | test_chembio, test_manifold |
| z (normalization) | `spaces.minmax_normalize:18-30`, `robustness.Normalizer:40-56` | test_spaces, test_robustness |
| ⊗ Kronecker | `context.conditional_mask_kronecker:184-195` | test_context |

**All 30 rows represented. The map's "پوشش کامل" claim for §13 is TRUE.**

### 2.2 §14 pipeline — step-by-step presence in `pipeline.py:OperatorChain.run` (103-219)

| Step | Doc requirement | Where | Trace key |
|---|---|---|---|
| 1 | collect raw input (u, context C) | `run` params `u_raw`, `raw_context`, `T_env`, `B_type`, `Psi_trauma` | (merged with 2) |
| 2 | normalize all to [0,1] | `_normalize:78-80` (registry + outlier clip) | `step1_2_u_normalized`, `step1_2_x_normalized` |
| 3 | build subspaces; M_S/M_B embedding if needed | block dims traced; embeddings NOT wired in-chain (Gap G3) | `step3_block_dims` |
| 4 | t = F_total x (couple Te/Tb, isolate trauma) | `pipeline.py:130-132` | `step4_t` |
| 5 | W_phys u → adjusted need (compensation) | `pipeline.py:136-137` | `step5_u_adjusted` |
| 6 | A(T) = A·diag(c(T)) | `_temperature_matrix:83-87` | `step6_AT` |
| 7 | A_filtered = A(T) ⊙ M_Ψ (+ P_Ψ, genetics) | `pipeline.py:143-149` | `step7_A_filtered` |
| 8 | [optional] Δh = TΨ; E = fᵀMh per perfume | `pipeline.py:151-159` (`use_chembio`, bridge, per-perfume E) | `step8_E` (when enabled) |
| 9 | A ← A_k; collision check → data-team warning | `_spectral_refine:90-100` | `step9_rank_used` + `warnings` |
| 10 | S = (A⊙M_Ψ)(W_phys u); block form equivalent | `pipeline.py:166-172` | `step10_S` |
| 11 | cosine similarity; optional orthogonal projection | `pipeline.py:174-206` (both branches) | `step11_cosine_similarities`, `nearest_achievable` |
| 12 | sorted ranking + custom formulation (modes A/B) | `pipeline.py:208-215` | (result fields `ranking`, `custom_formulation` — no trace key) |
| 13 | ML feedback (GD calibration of α,β,w_i,M_Ψ,M,T; matrix completion; nonlinear deviations) | string hook `trace["step13_hook"]:218`; actual GD in `calibration.py` (tested, Gap G4) | `step13_hook` (string) |

Steps 1–2 share a key, step 12 has no trace key, step 13 is a pointer string — substance present, presentation slightly thinner than the map's "step_trace شامل همه گام‌ها" claim.

### 2.3 Part 2 sections

| Section | Status | Implementation | Test |
|---|---|---|---|
| §1 identity/exec summary | informational (product framing) | `__init__.py:1-11` | — |
| §2 scientific pillars (Spence / Fialová / Buck&Axel) | informational | docstrings in `cross_modal.py`, `chembio.py` | — |
| §3 4-stage user workflow; no direct taste question; output modes A/B | IMPL+T | stage 1 `SensoryEmbedding`, stage 2 `MetabolicEmbedding`, stage 3 `FTotal`+chain, stage 4 `ranking`+`custom_formulation` | `test_journey.py` (4 tests incl. hospital-trauma effect) |
| §4 recommender: content-based, latent space, scalability, cold start | IMPL+T (cold start structural: no purchase-history input anywhere) | `scoring.py`, `spectral.py` | `test_scoring_projection.py::test_formula_invariant_to_dimension_growth`, `test_spectral.py` |
| §5 three-layer operator (converter / filter / hormonal scoring) | IMPL+T | layer mapping documented `pipeline.py:24-30`; realized as steps 4+8 / 6-7 / 8+10 | `test_pipeline.py::test_three_layer_reading`, `test_chembio.py::test_three_layer_operator_flow` |
| §6 grand scheme S = A(F_total x) + enriched form | IMPL+T | `coupling.grand_scheme`, `pipeline` step 10 | `test_coupling.py::test_grand_scheme_shapes` |
| §7 context layer: C vector; transform-vs-filter; adjusted needs = evaporation compensation; interaction; temperature-as-function | IMPL+T | `context.py`, `temperature.py`, `coupling.py` | `test_context.py`, `test_temperature.py` (compensation test asserts longevity need inflated in heat) |
| §8 independence vs correlation; two integration patterns | IMPL+T | `coupling.py`, `integration.py` (both paths, concatenation primary per ADR-3) | `test_coupling.py`, `test_integration.py` |
| §9 chem-bio bridge (3 components; bridge; structure-not-molecule; open objective) | IMPL+T (objective = open ML-1, given a generic practical form in `cost.py`) | `chembio.py` | `test_chembio.py` (7 tests) |
| §10 ML roles 1–4 (GD calibration / matrix completion / nonlinearity / manifold learning) + interpretability/learnability/sparsity mandates | IMPL+T — all four tasks realized: (1) `calibration.py` recovers α*=0.6, w*; (2) `spectral.matrix_completion`; (3) `cross_modal.kernelized` + in-skeleton nonlinear `PhysicalOperator`; (4) `manifold.py` ChemPsychTranslator (Isomap + ridge) — added 00:17, map updated 00:18 | see modules | `test_cost_calibration.py`, `test_spectral.py`, `test_cross_modal.py`, `test_manifold_psychometrics.py`, `test_interpret_cql.py` |
| §11 data schema | OUT-OF-ENGINE (justified): schemas are data-team deliverables in `docs/03_DATA_REQUIREMENTS.md`; engine ties normalization registry to DS-A2 (`Normalizer`, `FeatureSpace.ref_min/max`) | `spaces.py`, `robustness.py` | test_spaces, test_robustness |
| §12 category theory / CQL (horizon §15.5) | IMPL+T (stub-grade exporter: categories/functors/natural-transformation as schema comments + instance CSVs; not executable CQL semantics — acceptable for a horizon item the doc itself gates and warns about "gratuitous complexity") | `cql_export.py:31-96` | `test_interpret_cql.py::test_cql_schema_written`, `::test_cql_catalog_instance` |
| §13.1 genetics = constraint-not-scorer | IMPL+T (absolute removal, binary mask, row-level perfume removal) | `genetics.py` | `test_robustness_genetics.py` |
| §13.2 CQL for ML optimization | JUSTIFIABLY ABSENT — doc: "به‌صورت عنوان پژوهشی آینده باقی ماند و تفصیل داده نشد" | — | — |
| §13.3 time/season/occasion modules | PARTIAL by design — `tensor_policy` classifies time→operator, season/occasion→tensor; `ContextTensor` is the store; doc marks low priority | `tensor_layer.py` | `test_tensor.py` |
| §14 IP strategy | not code (organizational) | — | — |
| §15 team structure / mandates | modularity mandate honored (one class per F_total block); rest organizational | `coupling.py:67-101` | test_coupling |
| §16 mathematician/ML metaphor | philosophical; reflected in `calibration.py` docstring | — | — |
| §17 cost function (weighted euclidean; feedback loop) | IMPL+T (open item ADR-10 given a concrete tested form) | `cost.py:16-37` | `test_cost_calibration.py::test_weighted_distance_*`, `::test_loss_with_regularization` |
| §18 philosophy | not code | — | — |
| §19 pipeline diagram | IMPL+T (every box of the Mermaid/ASCII diagram maps to a pipeline stage or module; feedback loop = `cost.py` + `calibration.py`; demo exercises the flow) | `pipeline.py`, `scripts/demo.py` | test_pipeline, test_journey |
| §20 references | docstrings | — | — |
| ADR appendix 1–10 | 1,2,3,4,5,6,7,9,10 code-relevant and implemented (see rows above); ADR-8 (IP) organizational | — | — |

---

## 3. Gaps / Deviations

### Critical
**None.** No doc-defined structure, formula, rule, or numeric example of the mathematical engine is missing or contradicted.

### Minor

- **G1 — Tautological eigenvalue band in collision detection.** Doc §4.4 rule 2 requires "two perfumes on a shared eigenvector **with near eigenvalues**". `spectral.py:102-104` computes `same_strength = abs(self.s[comp] - self.s[comp]) / ...` — comparing the singular value to itself, always 0, so `same_eigenvalue_band` is always `True`. Verified at runtime (`same_eigenvalue_band: True` on every collision). The cosine part of the rule works; the eigenvalue-proximity criterion is vacuous, and no test asserts it.
- **G2 — Vacuous/misleading test.** `test_cross_modal.py::test_surjective_but_not_injective_allowed` constructs `L = [[1,0],[0,1],[0,0]]` then tests `CrossModalMap(L.T @ L)` — which is the 2×2 identity, i.e. **bijective** (verified). The name promises the surjective-but-not-injective design case of §5.5; the test only asserts the trivially-true `surjective`. The genuinely non-injective case IS covered by `test_noninjective_kernel_is_ambiguity_region`, so §5.5 remains tested, but this test proves nothing beyond rank arithmetic.
- **G3 — Pipeline step 3 does not wire M_S/M_B.** Doc §14 step 3: subspaces are built and, "if needed", each group is mapped into R^N by its embedding matrix. `pipeline.py:124-127` only records block dimensions ("embeddings would pre-map sensory/bio blocks via M_S / M_B when raw modalities are used" — comment). The journey test manually computes `v_sens + v_bio` before calling the chain. The embeddings exist and are tested (`cross_modal.py`), but the operator chain itself never invokes them.
- **G4 — Step 13 is a pointer, not a call.** `pipeline.py:218` writes a descriptive string into `step_trace["step13_hook"]`; the calibrator (`calibration.py`, tested, recovers α and w_i) is never invoked from the chain. The capability exists and is tested; the in-chain integration is a hook by name only. Doc §14 step 13 asks for estimation *from real user data* — the synthetic-data tests satisfy the spirit.
- **G5 — Ψ_trauma reaches the hormone bridge unnormalized.** In `pipeline.py:156-157`, `Psi_trauma` is passed raw to `bridge.delta_h`, while §14 step 2 requires all entries normalized to [0,1] before mixing. `u_raw` and `raw_context` ARE normalized; the ψ branch of step 8 is not. (Tests pass because they feed already-normalized ψ.)
- **G6 — Package API lags the newest modules.** `__init__.py` (written 00:04) does not import/export `manifold` or `psychometrics` (added 00:17). Tests import submodules directly, so nothing fails, but `from scent_matrix import ...` cannot reach them.
- **G7 — Stale claim in IMPLEMENTATION_MAP.md.** The run block still says "# 109 tests"; actual count is now **114** (5 new tests in `test_manifold_psychometrics.py`). The three new coverage rows for manifold/§12.3/§12.4 were correctly added at 00:18.

### Informational

- **I1 — `adjust_need` implements W_phys u as u / c (division), not multiplication.** Documented as map justification #1 and judged **sound**: the doc's own §8.4 step-2 example (search for *intrinsically higher* longevity in heat so the perceived level lands on the wish) forces inversion when the environment scales perception down; tested (`test_adjusted_need_hot_environment_raises_longevity_search`). Caveat worth recording: had the need-side and catalog-side used the *same* c(T), S = A·diag(c)·diag(1/c)·u would be temperature-invariant; the implementation avoids this by using two distinct parameterizations (evaporation anchors for A(T), k/synergy exponential for W_phys). That separation is a modeling choice the doc leaves open (RY-5/RY-6), not an error.
- **I2 — S and E fusion by addition.** `pipeline.py:169` uses `S = S + E` when the chem-bio layer is on. The doc says E is a "rival/complement" and step 11 says "max S (or E)" — it never defines the combination. Addition is a reasonable, unflagged choice (RY-17 keeps the integration open).
- **I3 — Kronecker realization is a token.** `conditional_mask_kronecker` returns the flat `kron(c_T, psi)` vector; the doc's M_Ψ(T) function and the "rank reduction afterwards" note are not implemented. Acceptable for an explicitly open problem (RY-3, §15.2: "طرح شده، محاسبه نشده") — counts as a reasonable tested realization.
- **I4 — CQL export is stub-grade.** `cql_export.py` emits comment-style `entity X` lines and instance CSVs, not valid CQL grammar; no actual migration is executed. The doc marks category theory/CQL a structural-scalability horizon "خارج از هسته جبری جاری" and the professor's warning against gratuitous complexity is quoted in the module. Classified as a reasonable (explicitly optional) realization, not a gap.
- **I5 — P_Ψ applied in feature space.** Doc §8.5 formula reads P_Ψ acting on the score vector (R^n); implementation applies an m×m projector to the feature vector / matrix columns (justification #3, algebraically equivalent via associativity when the forbidden region is a feature subspace). Projector properties and annihilation are tested. Defensible reading of an ambiguous doc ("بخش‌های ممنوعه فضای عطر").
- **I6 — Weak assertion in `test_nearest_achievable_pick`** (`assert 0 <= idx <= 1; assert dist >= 0`) — nearly tautological. The strong projection tests (`idempotent`, `sympy`, `residual ⊥ columns`) carry §3.4.
- **I7 — Dead-code oddity** in `test_pipeline.py:75`: `t = chain.step_trace if False else chain.F_total(x)`. Harmless; the assertions after it are real.
- **I8 — RY-11 (eigen-only recommendation pipeline)** from the open-issues doc is not separately realized; the chain's step 9 (score on rank-k refined A) is the closest in-pipeline use of the spectral basis. Doc lists it as open research — acceptable.
- **I9 — Third euclidean use.** §3.3 sanctions euclidean in exactly two places; the pipeline's no-input fallback (`pipeline.py:199-206`) picks the nearest catalog row by L2 in feature space. This is the §3.4 "shortest distance" concept, so arguably within sanction; noted for completeness.
- **I10 — Concurrency observation.** During this audit the implementer was still writing: `manifold.py` finalized 00:17:54, `IMPLEMENTATION_MAP.md` updated 00:18:08. The first pytest run (≈00:17:40) showed `test_translator_predicts_bio_from_psych` FAILING (corr 0.7586 < 0.8); after the 00:17:54 edit the same test passes deterministically (corr 0.9968). Final suite state at 00:20: **114 passed, 0 failed**. The audit reflects the final state.

### Judgment of the map's five documented justifications

1. **adjust_need compensation (division)** — SOUND (doc's own example demands it; tested).
2. **Piecewise-exponential evaporation** — SOUND (the doc's anchors — longevity 1.2@5°C → 1.0@25°C → 0.5@40°C — rise then fall and admit no single exponential; log-linear interpolation hits every anchor exactly, is continuous, and is exponential per segment; tested).
3. **P_Ψ in feature space via associativity** — SOUND with the I5 caveat (doc ambiguous; projector algebra tested).
4. **W_phys parametric hinge+exp form for RY-5** — SOUND (doc leaves f open; parameters deliberately left free for the ML loop, as the doc intends).
5. **0.504 vs 0.36** — SOUND (the doc's own Vérification note computes 0.504; the implementation asserts the exact value).

---

## 4. Test-Suite Audit Notes

**Run result (final):** `114 passed in 2.94s` (venv `tools/venv`, pytest from `E:\ROBO`). One transient failure observed mid-audit during concurrent edits (see I10); the suite is green as delivered. Demo (`scripts/demo.py`) runs and prints the §7.3 reference numbers (0.72/0.92, 0.504/0.944, [40,57]).

**Do the tests genuinely assert the doc's numbers? Yes, for every load-bearing example:**
- §2.3 matrix `[[0.9,0.2],[0.3,0.8],[0.5,0.5]]` — `test_feature_matrix.py::test_semantic_example_2_3` (values asserted cell-wise via row/column).
- §7.3 — `test_temperature.py::test_reference_worked_example_exact_numbers` asserts 0.72, 0.92, A_cold cell-exact, 0.504, 0.944, winner B in both regimes; `::test_cold_reorders_score_composition` asserts the doc's qualitative note (B's cold score >90% from longevity).
- c_hot=[1.5,0.5], c_cold=[0.4,1.2] — `test_temperature.py::test_hot_vector_semantics` (list equality) and constants at `temperature.py:22-23`.
- §9.2 α=0.5: [40,37]→[40,57] and W_int=[[1,0],[0.5,1]] — `test_coupling.py::test_one_way_coupling_reference_example` (exact).
- §12.4 table — `test_manifold_psychometrics.py::test_qualitative_matrix_matches_doc_table` asserts all 9 cells verbatim incl. the metallic/antiseptic annotations in the module constant.
- §12.2 z-formula and the 37-vs-0.2 motivation — `test_spaces.py::test_minmax_normalization_rule`, `::test_body_temp_must_not_crush_trauma_coefficient`.
- §8.4 soap mask — `test_context.py::test_soap_mask_kills_perfume_a` (score crushed regardless of other strengths) + end-to-end `test_journey.py::test_hospital_trauma_shapes_the_recommendation` (masked pipeline ranks soapy perfumes lower than unmasked, distributionally).
- §3.4 — property tests (P²=P, P=Pᵀ numerically AND symbolically via sympy; residual orthogonal to col(A)).
- §12.5 interpretability — `test_interpret_cql.py::test_score_decomposition_sums_to_total` decomposes the worked example's 0.72 into per-feature parts.

**Quality issues found (already listed):** one vacuous test (G2), one nearly-tautological test (I6), one dead-code expression (I7), one untested tautological branch (G1). Everything else asserts real properties: Eckart–Young optimality, kernel-beats-linear on nonlinear data, GD parameter recovery (α*=0.6 to <0.05; w* to atol 0.05), CP exact recovery of a known rank-2 tensor, matrix-completion known-entry immutability, block isolation byte-identity after adding genetics, ridge rescue of a singular Gram matrix, raw-data immutability under outlier clipping. Coverage is dense: 114 tests over ~1,900 lines of engine code, mapping roughly one test per doc clause.

**Test-to-module mapping:** every module has a dedicated test file; `pipeline.py` is exercised by three files (pipeline, journey, chembio optional-layer); the two newest modules are covered by `test_manifold_psychometrics.py` but not exported from the package `__init__` (G6).

---

## 5. Summary

The implementation is a faithful, near-complete realization of `01_ARCHITECTURE.md`: all 30 §13 symbols, all 13 pipeline steps, all Part-1 formulas, all code-relevant Part-2 sections, all 10 ADRs, and tested realizations of every §15 open problem. All doc numeric examples are asserted exactly. Remaining findings are 7 minor (one vacuous code branch, one vacuous test, two pipeline integration thin-spots, one normalization miss, API lag, stale doc claim) and 10 informational — none undermines the doc's core contract.
