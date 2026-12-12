"""Offline chemical-structure predictor with participant-independent dataset evaluation."""

import ast
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from rdkit import Chem, DataStructs, RDLogger
from rdkit.Chem import rdFingerprintGenerator
from sklearn.linear_model import Ridge
from sklearn.model_selection import GroupShuffleSplit
from rdkit.Chem.Scaffolds import MurckoScaffold

from profile_preview import DATA
from scent_matrix.olfaction import (ACCORDS, build_R_from_lexicon, build_Y_leffingwell,
                                   compute_group_membership, fit_perceptual_basis_from_pyrfume,
                                   validate_on_dream, DESCRIPTOR_TO_ACCORD)


def main():
    RDLogger.DisableLog("rdApp.warning")
    folder = DATA / "external/pyrfume"
    basis, baseline = fit_perceptual_basis_from_pyrfume(str(folder))
    old = validate_on_dream(basis, str(folder), fit_groups=baseline["groups"])
    aliases = {"grassy": "green", "plum": "fruity", "orris": "powdery"}
    DESCRIPTOR_TO_ACCORD.update(aliases)
    frame, labels, names = build_Y_leffingwell(str(folder))
    mapping, lexicon = build_R_from_lexicon(names)
    generator = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=1024, includeChirality=True)
    def encode(smiles):
        mol = Chem.MolFromSmiles(str(smiles))
        if mol is None:
            return None
        array = np.zeros(1024)
        DataStructs.ConvertToNumpyArray(generator.GetFingerprint(mol), array)
        return array
    valid = [i for i, smile in enumerate(frame.IsomericSMILES) if Chem.MolFromSmiles(str(smile))]
    frame, labels = frame.iloc[valid].reset_index(drop=True), labels[valid]
    molecules = [Chem.MolFromSmiles(str(s)) for s in frame.IsomericSMILES]
    canonical = [Chem.MolToSmiles(m, isomericSmiles=False) for m in molecules]
    # Acyclic molecules share one scaffold group. Stereoisomers share keys.
    scaffolds = [MurckoScaffold.MurckoScaffoldSmiles(mol=m, includeChirality=False) or "acyclic"
                 for m in molecules]
    X = np.stack([encode(s) for s in frame.IsomericSMILES])
    Y = labels @ mapping
    Y = np.divide(Y, Y.sum(axis=1, keepdims=True), out=np.zeros_like(Y), where=Y.sum(axis=1, keepdims=True)>0)
    train, validation = next(GroupShuffleSplit(n_splits=1, test_size=.2, random_state=20261127).split(X, groups=scaffolds))
    trials = []
    for alpha in (1.,10.,100.):
        model = Ridge(alpha=alpha).fit(X[train], Y[train])
        error = float(np.mean((model.predict(X[validation])-Y[validation])**2))
        trials.append((error, alpha))
    alpha = min(trials)[1]
    model = Ridge(alpha=alpha).fit(X,Y)
    dream = pd.read_csv(folder/"keller_2016_molecules.csv")
    ratings = pd.read_csv(folder/"prediction_keller_2016.csv").pivot_table(
        index="CID", columns="Descriptor", values="Ave Rating")
    predictions, ids, overlap = [], [], 0
    training_keys = set(canonical)
    for row in dream.itertuples():
        mol = Chem.MolFromSmiles(str(row.CanonicalSMILES))
        if mol is None:
            continue
        if Chem.MolToSmiles(mol,isomericSmiles=False) in training_keys:
            overlap += 1
            continue
        predictions.append(encode(row.CanonicalSMILES))
        ids.append(row.CID)
    predicted = model.predict(np.stack(predictions))
    independent_smiles = dream.set_index("CID").loc[ids, "CanonicalSMILES"].tolist()
    group_vectors, groups, bad = compute_group_membership(independent_smiles)
    assert not bad
    group_vectors = group_vectors[:, [groups.index(g) for g in baseline["groups"]]]
    sums = group_vectors.sum(axis=1, keepdims=True)
    group_vectors = np.divide(group_vectors, sums, out=np.full_like(group_vectors,1/group_vectors.shape[1]), where=sums>0)
    group_predicted = group_vectors @ basis.P
    fair_baseline = {}
    metrics = {}
    truth = ratings.reindex(ids)
    for descriptor in truth:
        accord = DESCRIPTOR_TO_ACCORD.get(descriptor.lower())
        if accord not in ACCORDS:
            continue
        x,y = predicted[:,ACCORDS.index(accord)], truth[descriptor].to_numpy()
        keep = np.isfinite(y)
        if keep.sum() >=30 and np.std(x[keep])>0 and np.std(y[keep])>0:
            metrics[descriptor] = float(np.corrcoef(x[keep],y[keep])[0,1])
            group_x = group_predicted[:,ACCORDS.index(accord)]
            if np.std(group_x[keep])>0:
                fair_baseline[descriptor] = float(np.corrcoef(group_x[keep],y[keep])[0,1])
    # GoodScents lacks SMILES. Join by CID only to structures already present in
    # DREAM, then exclude every Leffingwell training entity before evaluation.
    odor = pd.read_csv(folder/"goodscents_data_rw_odor.csv")
    opl = pd.read_csv(folder/"goodscents_data_rw_opl.csv", low_memory=False)
    joined = odor.merge(opl[["TGSC ID","CID"]],on="TGSC ID").dropna(subset=["CID"])
    joined["CID"] = pd.to_numeric(joined.CID,errors="coerce")
    joined = joined[joined.CID.isin(ids)]
    good = {}
    for row in joined.itertuples(index=False):
        cid = int(row[joined.columns.get_loc("CID")])
        try:
            tags = ast.literal_eval(row[joined.columns.get_loc("Tags")])
        except (ValueError,SyntaxError):
            continue
        vector = good.setdefault(cid,np.zeros(24))
        for tag in tags:
            accord = DESCRIPTOR_TO_ACCORD.get(str(tag).lower())
            if accord in ACCORDS:
                vector[ACCORDS.index(accord)] = 1
    good_metrics = {}
    if good:
        good_ids = sorted(good)
        actual = np.stack([good[c] for c in good_ids])
        guess = predicted[[ids.index(c) for c in good_ids]]
        for j, accord in enumerate(ACCORDS):
            if actual[:,j].sum()>=5 and np.std(actual[:,j])>0 and np.std(guess[:,j])>0:
                good_metrics[accord] = float(np.corrcoef(guess[:,j],actual[:,j])[0,1])
    mean = float(np.mean(list(metrics.values())))
    # Resample molecules jointly across all descriptors, preserving correlations
    # between ratings of the same molecule.
    rng = np.random.default_rng(20261127)
    bootstrapped = []
    for _ in range(500):
        sample = rng.integers(0,len(ids),len(ids))
        newer, previous = [], []
        for descriptor in metrics:
            j = ACCORDS.index(DESCRIPTOR_TO_ACCORD[descriptor.lower()])
            y = truth[descriptor].to_numpy()[sample]
            x, old_x = predicted[sample,j], group_predicted[sample,j]
            keep = np.isfinite(y)
            if min(np.std(y[keep]), np.std(x[keep]), np.std(old_x[keep]))>0:
                newer.append(np.corrcoef(x[keep],y[keep])[0,1])
                previous.append(np.corrcoef(old_x[keep],y[keep])[0,1])
        if len(newer) == len(metrics):
            bootstrapped.append([np.mean(newer),np.mean(newer)-np.mean(previous)])
    result = {"training_molecules": len(X), "fingerprint_bits":1024,
        "tuning": {"split":"Murcko scaffold groups including one acyclic group",
                   "validation_mse_by_alpha":trials,"chosen_alpha":alpha},
        "lexicon":dict(lexicon, explicit_local_aliases=aliases),
        "same_independent_dream_group_baseline": {"mean_r":float(np.mean(list(fair_baseline.values()))),
                                                "per_descriptor":fair_baseline, "n":len(ids)},
        "reference_group_baseline_dream": {"mean_r":float(np.mean([r["pearson_r"] for r in old.values()])),
                                         "evaluation":"Reference evaluator includes overlapping entities"},
        "fingerprint_dream": {"n":len(ids),"excluded_training_entities":overlap,
                             "mean_r":mean,"per_descriptor":metrics,
                             "molecule_bootstrap_95_mean_r":np.quantile(np.array(bootstrapped)[:,0],[.025,.975]).tolist(),
                             "molecule_bootstrap_95_gain_over_group_baseline":np.quantile(np.array(bootstrapped)[:,1],[.025,.975]).tolist(),
                             "passes_reference_target":mean>=.3 and min(metrics.values())>=-.1},
        "goodscents": {"n_structures_with_independent_labels":len(good),"per_accord":good_metrics,
                       "coverage":"Available CID intersection only. DREAM structures reused; labels from GoodScents."}}
    output = Path(__file__).with_name("molecular-results.json")
    output.write_text(json.dumps(result,indent=2),encoding="utf-8")
    np.savez_compressed(output.with_suffix(".npz"),coef=model.coef_,intercept=model.intercept_,
                        accords=ACCORDS,alpha=alpha,fingerprint_bits=1024,radius=2,include_chirality=True)
    print("PASS execution; DREAM mean r",mean,"target met",result["fingerprint_dream"]["passes_reference_target"],
          "GoodScents structures",len(good))


if __name__ == "__main__":
    main()
