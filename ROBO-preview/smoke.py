"""Exercise the connected path on the real ROBO catalog with synthetic answers."""

import numpy as np

from profile_preview import ProfilePreview


model = ProfilePreview(catalog_scope="reference")
answers = {"Q1_audio": "bass", "Q2_color": "orange_red", "Q3_mood": "calm"}


def run(profile=answers, avoid=(), temp_c=22, hours=2):
    return model.recommend(profile, avoid, temp_c=temp_c, hours=hours)


baseline, info = run()
assert len(model.features) == 24
assert len(baseline.ranking) > 1000 and np.isfinite(baseline.S).all()
assert info == {"mask": {}, "unsupportedAvoidances": []}
assert baseline.step_trace["temperature_mode"] == "perceived"
np.testing.assert_array_equal(
    baseline.step_trace["step7_A_filtered"], baseline.step_trace["step6_AT"]
)

for update in ({"Q1_audio": "high"}, {"Q2_color": "blue_teal"}, {"Q3_mood": "energy"},
               {"Q5_diet": "protein"}, {"Q5_diet": "plant"},
               {"Q6_activity": "high"}, {"Q6_activity": "low"}):
    variant, _ = run(answers | update)
    assert not np.allclose(variant.S, baseline.S), update

fresh_answers = answers | {"Q1_audio": "high", "Q2_color": "blue_teal"}
fresh_baseline, _ = run(fresh_answers)
masked, info = run(fresh_answers, avoid=["soap_antiseptic", "smoke_burn"])
assert info == {"mask": {"fresh": 0.0}, "unsupportedAvoidances": ["smoke_burn"]}
assert np.all(masked.step_trace["step7_A_filtered"][:, model.features.index("fresh")] == 0)
assert not np.allclose(masked.S, fresh_baseline.S)
assert np.all(masked.S <= fresh_baseline.S + 1e-10)
_, combined = run(avoid=["soap_antiseptic", "chlorine_detergent", "hospital_clinical"])
assert combined == {"mask": {"fresh": 0.0, "synthetic": 0.5}, "unsupportedAvoidances": []}
repeat, _ = run()
np.testing.assert_array_equal(repeat.S, baseline.S)
for variant, _ in (run(temp_c=32), run(hours=6)):
    assert not np.allclose(variant.S, baseline.S)
try:
    run(answers | {"Q1_audio": "unknown"})
except ValueError:
    pass
else:
    raise AssertionError("An invalid profile response was accepted")

print(f"PASS: {len(baseline.ranking):,} perfumes, {len(model.features)} accords")
for label, result in (("Warm / calm", baseline), ("Bright / cool", fresh_baseline),
                      ("Bright / cool, soap avoidance", masked)):
    print(label)
    for item in result.ranking[:3]:
        print(f"  {item['perfume']}: {item['score']:.4f}")
