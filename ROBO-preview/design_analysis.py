"""Reproducible pre-study design calculations. Generated outcomes are synthetic."""

from itertools import product
import json
from math import ceil
from pathlib import Path
from statistics import NormalDist

import numpy as np
from scipy.optimize import minimize
from scent_matrix.conditional import choose_conditional_model
from scent_matrix.psychometrics import QUALITATIVE_MAPPING
from profile_preview import ProfilePreview


def fit_weights(scores, ratings):
    """Least squares on the three-weight simplex, with a free intercept."""
    centered = scores - scores.mean(axis=0)
    contrasts = centered[:, :2] - centered[:, 2:3]
    if np.linalg.matrix_rank(contrasts) < 2:
        raise ValueError("Exposure scores cannot identify two independent weight contrasts")
    residuals = ratings - ratings.mean()
    def loss(w):
        return np.mean((centered @ w - residuals) ** 2)
    fitted = minimize(loss, np.full(3, 1/3), bounds=[(0, 1)] * 3,
                      constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1}],
                      method="SLSQP", tol=1e-11)
    if not fitted.success:
        raise RuntimeError(fitted.message)
    return fitted.x


def main():
    model = ProfilePreview(max_perfumes=10)
    # Linear input directions before the reference model's clipping and scaling.
    directions = list(model.sensory.T)
    for mood in ("calm", "energy"):
        directions.append([QUALITATIVE_MAPPING[mood].get(f, 0) for f in model.features])
    for targets in ({"sweet", "animal"}, {"fresh", "citrus"}):
        directions.append([float(f in targets) for f in model.features])
    design_rank = int(np.linalg.matrix_rank(directions))
    z = NormalDist()
    adjusted = z.inv_cdf(1 - .05 / (2 * 21))
    samples = []
    for sd, rho, effect in product((1.5, 2.0), (.3, .6), (.5, 1.0)):
        n = ceil(4 * sd**2 * (1-rho) * (adjusted + z.inv_cdf(.8))**2 / effect**2)
        samples.append(dict(sd=sd, correlation=rho, effect=effect, paired_participants=n,
                            sufficient_at_300=n <= 300))
    rng = np.random.default_rng(20261127)
    true = np.array([.5, .2, .3])
    scores = rng.uniform(0, 10, (10000, 3))
    ratings = scores @ true + rng.normal(0, 2, len(scores))
    weights = fit_weights(scores, ratings)
    assert np.max(np.abs(weights - true)) < .05
    try:
        fit_weights(np.ones_like(scores), ratings)
    except ValueError:
        pass
    else:
        raise AssertionError("Degenerate design accepted")
    local_n = 300
    sampling_variance, between_variance = 4 / local_n, .04
    differences = rng.normal(0, np.sqrt(between_variance), 10000)
    local = differences + rng.normal(0, np.sqrt(sampling_variance), 10000)
    simulated_prior_weight = sampling_variance / (sampling_variance + between_variance)
    mse = {label: float(np.mean((pred - differences)**2)) for label, pred in
           (("prior", 0), ("local", local), ("pooled", (1-simulated_prior_weight) * local))}
    assert mse["pooled"] < min(mse["local"], mse["prior"])
    result = {
        "input_directions_before_clipping": {"rank": design_rank, "accords": len(model.features),
            "interpretation": "Available linear seed directions cannot identify 24 independent preference coefficients."},
        "two_by_two_paired_design": samples,
        "synthetic_subsystem_weight_recovery": {"truth": true.tolist(), "fit": weights.tolist(),
            "observations": len(scores), "noise_sd": 2, "scale": "unbounded continuous latent score"},
        "simulated_prior_transfer_mse": mse,
        "avoidance_planning": {
            "conservative_n_per_category_for_95pct_halfwidth_0.10": ceil(1.96**2 * .25 / .1**2),
            "assumption": "Independent participants; approximate simple random sample. Opt-in estimates apply to respondents.",
            "hypothetical_prevalences": [.6, .3, .1],
            "decisions_by_misfit_cost": {cost: choose_conditional_model(.6,.3,.1,3,10,cost)["decision"]
                                         for cost in (5,10,25,100,200)}},
    }
    path = Path(__file__).with_name("design-results.json")
    path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(path, "input rank", design_rank, "synthetic fitted weights", weights)


if __name__ == "__main__":
    main()
