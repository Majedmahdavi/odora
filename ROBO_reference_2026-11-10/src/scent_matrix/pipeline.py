"""§14 — The end-to-end operator chain (numbered pipeline) and part 2 §5
(the three-layer operator architecture).

The whole system is one operator chain from raw input to the final score
vector.  The 13 numbered steps of §14:

 1. collect raw input (questionnaire, psychophysics, lifestyle, context)
 2. normalize everything to [0, 1]
 3. build subspaces (sensory/bio/psych; embeddings M_S, M_B if needed)
 4. context preprocessing with block-diagonal F_total (t = F_total x)
 5. physical operator W_phys = f(T, B) on the user need -> adjusted need
 6. temperature on the catalog: A(T) = A . diag(c(T))
 7. psychological filter: A_filtered = A(T) ⊙ M_Psi
 8. [optional future layer] chemistry-biology: Delta h = T Psi; E = f^T M h
 9. spectral refinement: A <- A_k (PCA / rank-k denoising, collision check)
10. final scoring — synthesis equation S = (A ⊙ M_Psi)(W_phys u) or
    block form S = A (F_total x)
11. similarity & selection: cosine on the unit sphere, optional orthogonal
    projection for the nearest achievable recommendation
12. output: sorted ranking (or custom formulation vector)
13. ML feedback loop: gradient-descent calibration of the free numbers
    (lives in calibration.py; the pipeline exposes the hook)

Three-layer reading (part 2 §5):
  Layer 1 — converter: raw inputs -> hypothetical biological state
            (F_total, M_S, M_B, Delta h = T Psi)
  Layer 2 — biological filter on the perfume matrix (A ⊙ M_Psi, P_Psi,
            genetic constraints, W_phys-adjusted needs)
  Layer 3 — hormonal-match scoring (S, and bilinear E = f^T M h)
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .context import NullSpaceProjector, PhysicalOperator, PsychologicalMask
from .coupling import FTotal
from .cross_modal import MetabolicEmbedding, SensoryEmbedding
from .robustness import Normalizer, clip_outliers
from .scoring import cosine_similarity
from .spectral import SpectralEngine

__all__ = ["OperatorChain", "PipelineResult"]


@dataclass
class PipelineResult:
    step_trace: dict = field(default_factory=dict)
    S: np.ndarray | None = None
    E: np.ndarray | None = None
    ranking: list = field(default_factory=list)
    custom_formulation: np.ndarray | None = None
    nearest_achievable: dict | None = None
    warnings: list = field(default_factory=list)


@dataclass
class OperatorChain:
    """Configurable realization of the full 13-step chain."""

    A: np.ndarray                              # base catalog matrix at 25 C
    feature_names: list[str]
    perfume_names: list[str]
    F_total: FTotal
    phys: PhysicalOperator                     # W_phys = f(T, B)
    mask: PsychologicalMask
    need_normalizer: Normalizer                # feature-space needs (dim m)
    context_normalizer: Normalizer             # augmented context vector (dim = F_total)
    evaporation: object = None                 # callable T -> c(T) (§7.4)
    null_projector: NullSpaceProjector | None = None
    rank_k: int | None = None                  # §4.3 spectral refinement
    use_chembio: bool = False                  # §14 step 8 (optional layer)
    chembio: dict | None = None                # {"M": AffinityMatrix, "F_mol": ..., "bridge": HormoneBridge}
    genetic_filter: object = None              # GeneticsConstraint (§8.7)
    M_S: SensoryEmbedding | None = None        # §5.3 sensory embedding (step 3)
    M_B: MetabolicEmbedding | None = None      # §5.4 metabolic embedding (step 3)
    L_final: np.ndarray | None = None          # §9.4 final map: F_total output -> feature space
    # §8.4 revision 2026-11-09 (finding RY-5): exactly ONE temperature path —
    # "perceived": scale the catalog only (S = (A(T) ⊙ M) u, §7.3 worked example);
    # "compensated": adjust the need only (S = (A ⊙ M)(W_phys u), §8.4 boxed form);
    # "both" cancels or doubles the operator and is forbidden.
    temperature_mode: str = "perceived"

    # -- step 2 -----------------------------------------------------------
    def _normalize(self, raw, normalizer: Normalizer) -> np.ndarray:
        z = normalizer(raw)
        return clip_outliers(z, 0.0, 1.0)

    # -- step 6 -----------------------------------------------------------
    def _temperature_matrix(self, T: float) -> np.ndarray:
        if self.evaporation is None:
            return np.asarray(self.A, dtype=float)
        c = np.asarray(self.evaporation(T), dtype=float).ravel()
        return np.asarray(self.A, dtype=float) * c[None, :]

    # -- step 9 -----------------------------------------------------------
    def _spectral_refine(self, A_ctx) -> tuple[np.ndarray, list]:
        warnings: list = []
        eng = SpectralEngine(A_ctx)
        collisions = eng.detect_collisions()
        # §4.4 rule: warn only when both conditions hold — shared eigenvector
        # AND near projection strengths (band-True pairs are "practically one")
        collisions = [c for c in collisions if c.get("same_eigenvalue_band")]
        if collisions:
            warnings.append(
                f"{len(collisions)} practically-identical perfume pairs detected (same eigen-perfume, "
                "near strengths) — request more distinguishing features from the data team (§4.4)"
            )
        k = self.rank_k or eng.optimal_k()
        return eng.rank_k(k), warnings

    # -- the chain ---------------------------------------------------------
    def run(self, u_raw=None, T_env: float = 25.0, B_type: float = 1.0, raw_context=None,
            Psi_trauma=None, with_projection: bool = True,
            raw_perfume_space_point: np.ndarray | None = None,
            sensory_input=None, bio_input=None) -> PipelineResult:
        """Execute the 13-step operator chain.

        ``u_raw``: the user's need vector in feature space.  Alternatively
        (§14 step 3), pass raw modalities: ``sensory_input=(f, c)`` and/or
        ``bio_input`` — they are embedded through the chain's M_S / M_B and
        summed into the need vector.  ``raw_context``: the augmented
        context vector [physical | psychological | genetics] consumed by
        F_total (§9).  T_env/B_type always drive the physical operator and
        A(T).
        """
        res = PipelineResult()
        trace = res.step_trace
        if self.temperature_mode not in ("perceived", "compensated"):
            raise ValueError(
                'temperature_mode must be "perceived" or "compensated"; applying the '
                "temperature operator to both sides cancels it in score form or doubles "
                "it in recovery form (finding RY-5, architecture §8.4 revision)"
            )

        # step 1-2: raw inputs -> normalized [0, 1]
        if u_raw is None and (sensory_input is None and bio_input is None):
            raise ValueError("provide either u_raw or raw modalities (sensory_input/bio_input)")
        if u_raw is not None and (sensory_input is not None or bio_input is not None):
            raise ValueError("pass either u_raw OR raw modalities, not both")
        if u_raw is None:
            u_raw = np.zeros(self.A.shape[1])
            if sensory_input is not None:
                if self.M_S is None:
                    raise ValueError("sensory_input given but no M_S embedding configured")
                u_raw = u_raw + self.M_S(*sensory_input)
            if bio_input is not None:
                if self.M_B is None:
                    raise ValueError("bio_input given but no M_B embedding configured")
                u_raw = u_raw + self.M_B(bio_input)
            u_raw = clip_outliers(u_raw, 0.0, 1.0)
        u = self._normalize(u_raw, self.need_normalizer)
        trace["step1_2_u_normalized"] = u.copy()
        if raw_context is not None:
            x = self._normalize(raw_context, self.context_normalizer)
            trace["step1_2_x_normalized"] = x.copy()

        # step 3: subspaces — sensory/bio blocks embedded via M_S / M_B into
        # the feature space, psych block carried by the context vector; the
        # direct-sum block structure records the decomposition.
        if sensory_input is not None or bio_input is not None:
            trace["step3_embeddings_used"] = {
                "sensory": sensory_input is not None,
                "metabolic": bio_input is not None,
            }
        trace["step3_block_dims"] = [b.matrix().shape[0] for b in self.F_total._blocks()]

        # step 4: t = F_total x  (couple T_e/T_b inside B_Phys, isolate trauma)
        t = None
        if raw_context is not None:
            t = self.F_total(x)
            trace["step4_t"] = t.copy()

        # steps 5+6 (revision 2026-11-09): exactly ONE temperature path.
        # perceived  -> step 5: need unchanged; step 6: A(T) = A . diag(c(T))
        # compensated-> step 5: u' = W_phys-compensated need; step 6: A raw
        if self.temperature_mode == "compensated":
            u_adjusted = self.phys.adjust_need(u, T_env, B_type)
            A_T = np.asarray(self.A, dtype=float)
        else:
            u_adjusted = u
            A_T = self._temperature_matrix(T_env)
        trace["step5_u_adjusted"] = u_adjusted.copy()
        trace["step6_AT"] = A_T.copy()
        trace["temperature_mode"] = self.temperature_mode

        # step 7: psychological filter A_filtered = A(T) ⊙ M_Psi (+ genetics)
        A_filt = self.mask.apply(A_T)
        if self.genetic_filter is not None:
            A_filt = self.genetic_filter.apply_to_features(A_filt)
        if self.null_projector is not None:
            A_filt = self.null_projector(A_filt)
        trace["step7_A_filtered"] = A_filt.copy()

        # step 8: optional chemistry-biology layer (E = f^T M h, Delta h = T Psi)
        E = None
        if self.use_chembio and self.chembio is not None:
            cb = self.chembio
            h = cb["h_base"]
            if Psi_trauma is not None and "bridge" in cb:
                # step-2 discipline applies here too: trauma weights enter [0,1]
                psi_norm = clip_outliers(np.asarray(Psi_trauma, dtype=float).ravel(), 0.0, 1.0)
                h = h + cb["bridge"].delta_h(psi_norm)
            E = np.array([cb["M"].score(f, h) for f in cb["F_mol"]])
            trace["step8_E"] = E.copy()

        # step 9: spectral refinement + collision control
        A_final, warnings = self._spectral_refine(A_filt)
        res.warnings.extend(warnings)
        trace["step9_rank_used"] = int(np.linalg.matrix_rank(A_final))

        # step 10: final scoring — the doc's two equivalent boxed forms.
        # Synthesis equation (§8.4): S = (A ⊙ M_Psi)(W_phys u).
        u_eff = u_adjusted
        if self.L_final is not None and t is not None:
            # Block form (§9.4): the preprocessed context t = F_total x is
            # mapped into feature space by L and fused with the adjusted
            # need — S = A (L F_total x) blended with the synthesis form.
            context_contribution = np.asarray(self.L_final, dtype=float) @ t
            if context_contribution.shape != u_adjusted.shape:
                raise ValueError("L_final must map F_total's dimension onto the feature space")
            u_eff = u_adjusted + context_contribution
            trace["step10_context_contribution"] = context_contribution.copy()
            trace["step10_S_block_form"] = (A_final @ context_contribution).copy()
        S = A_final @ u_eff
        if E is not None:
            S = S + E  # mechanistic complement (§11.3): E rivals/complements S
        res.S = S
        res.E = E
        trace["step10_S"] = S.copy()

        # step 11: similarity & selection (§12.1: a degenerate all-zero need
        # is treated as an outlier case — cosine undefined, similarities 0).
        # Vectorized: catalog scale (40k perfumes) forbids a Python loop.
        nu = np.linalg.norm(u_eff)
        if nu > 0:
            row_norms = np.linalg.norm(A_final, axis=1)
            dots = A_final @ u_eff
            sims = np.where(row_norms > 0, dots / (nu * np.where(row_norms > 0, row_norms, 1.0)), 0.0)
        else:
            sims = np.zeros(len(A_final))
        trace["step11_cosine_similarities"] = np.asarray(sims)
        if with_projection:
            # §3.4 lives in perfume space R^n: a *raw user point over the
            # catalog* is projected onto the subspace spanned by A's columns
            # (nearest achievable recommendation).  When no raw R^n point is
            # supplied, fall back to the nearest catalog row to the need
            # vector in feature space.
            if raw_perfume_space_point is not None:
                from .projection import nearest_achievable

                if A_final.shape[0] > 5000:
                    raise ValueError(
                        "perfume-space projection is O(n^2) memory; with "
                        f"n={A_final.shape[0]} use a subsample (max_perfumes) or the "
                        "feature-space fallback (omit raw_perfume_space_point)"
                    )
                # after rank-k refinement A may be column-rank-deficient by
                # design; the §12.1 ridge guard keeps (A^T A)^{-1} usable
                projected, best_idx, dist = nearest_achievable(
                    raw_perfume_space_point, A_final, ridge=1e-8
                )
                res.nearest_achievable = {
                    "space": "perfume",
                    "projected_point": projected,
                    "perfume_index": int(best_idx),
                    "perfume": self.perfume_names[best_idx],
                    "distance": dist,
                }
            else:
                d = np.linalg.norm(A_final - u_adjusted[None, :], axis=1)
                best_idx = int(np.argmin(d))
                res.nearest_achievable = {
                    "space": "feature",
                    "perfume_index": best_idx,
                    "perfume": self.perfume_names[best_idx],
                    "distance": float(d[best_idx]),
                }

        # step 12: output — ranking + custom formulation vector
        order = np.argsort(-S)
        res.ranking = [
            {"rank": r + 1, "perfume": self.perfume_names[int(i)], "score": float(S[i]),
             "cosine_to_need": float(sims[int(i)])}
            for r, i in enumerate(order)
        ]
        res.custom_formulation = u_adjusted.copy()  # mode B: the need vector as buildable spec

        # step 13: ML feedback loop — gradient-descent calibration of the
        # skeleton's free numbers against realized user satisfaction; the
        # runnable entry point is OperatorChain.calibrate (below).
        trace["step13_hook"] = "OperatorChain.calibrate (calibration.GradientDescentCalibrator)"
        return res

    # -- §14 step 13: the runnable calibration loop --------------------------
    def calibrate(self, samples, theta0=None, lr: float = 0.05, max_steps: int = 60):
        """Tune the coupling coefficients (alpha, beta) of B_Phone/B_Phys
        against realized satisfaction samples with gradient descent.

        ``samples``: list of dicts with keys ``u_raw``, ``T_env``, ``B_type``,
        ``raw_context`` (optional) and ``realized_S`` (the satisfaction the
        user actually expressed, e.g. from the cost-function feedback of
        part 2 §17).  Returns the calibrator's fit dict; the chain's
        PhysicalBlock is updated in place with the tuned coefficients.
        """
        from .calibration import GradientDescentCalibrator

        if theta0 is None:
            theta0 = np.array([
                self.F_total.b_phys.coupling.alpha,
                self.F_total.b_phys.coupling.beta,
            ])
        alpha0, beta0 = float(theta0[0]), float(theta0[1])

        def objective(theta):
            self.F_total.b_phys.coupling.alpha = float(theta[0])
            self.F_total.b_phys.coupling.beta = float(theta[1])
            err = 0.0
            for s in samples:
                res = self.run(
                    u_raw=s["u_raw"], T_env=s["T_env"], B_type=s["B_type"],
                    raw_context=s.get("raw_context"), with_projection=False,
                )
                err += float(np.sum((res.S - np.asarray(s["realized_S"])) ** 2))
            return err / len(samples)

        cal = GradientDescentCalibrator(objective, lr=lr, max_steps=max_steps)
        out = cal.fit(np.array([alpha0, beta0]))
        self.F_total.b_phys.coupling.alpha = float(out["theta"][0])
        self.F_total.b_phys.coupling.beta = float(out["theta"][1])
        out["tuned"] = {"alpha": self.F_total.b_phys.coupling.alpha,
                        "beta": self.F_total.b_phys.coupling.beta}
        return out
