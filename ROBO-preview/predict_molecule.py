"""Predict the model's accord scores for a SMILES structure."""

import argparse
import json
from pathlib import Path

import numpy as np
from rdkit import Chem, DataStructs
from rdkit.Chem import rdFingerprintGenerator


def predict(smiles):
    molecule = Chem.MolFromSmiles(smiles)
    if molecule is None:
        raise ValueError("Invalid SMILES")
    with np.load(Path(__file__).with_name("molecular-results.npz")) as model:
        bits = np.zeros(int(model["fingerprint_bits"]))
        generator = rdFingerprintGenerator.GetMorganGenerator(
            radius=int(model["radius"]), fpSize=len(bits),
            includeChirality=bool(model["include_chirality"]))
        DataStructs.ConvertToNumpyArray(generator.GetFingerprint(molecule), bits)
        scores = model["coef"] @ bits + model["intercept"]
        return {"canonical_smiles":Chem.MolToSmiles(molecule),
                "raw_accord_predictions":dict(zip(model["accords"].tolist(), scores.tolist())),
                "status":"Experimental prediction; compound and mixture measurements pending"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("smiles")
    args = parser.parse_args()
    print(json.dumps(predict(args.smiles),indent=2))
