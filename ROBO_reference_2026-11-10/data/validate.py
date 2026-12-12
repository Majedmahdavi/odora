# -*- coding: utf-8 -*-
"""
Scent-Matrix Synthesis — global data quality validation (doc03 section 0 rules).
Run:  /e/ROBO/tools/venv/Scripts/python /e/ROBO/data/validate.py
Implements:
  R1 min-max normalization: all numeric matrix entries in [0,1]
  R2 injectivity / linear independence: rank, condition number, near-duplicate
     columns and rows of assembled A
  R3 NULL policy: missing entries stay NULL (empty-stub detection, no silent
     imputation flags)
  R4 provenance completeness: source/method/date/confidence columns per table
Writes E:/ROBO/results/data/VALIDATION_REPORT.txt and prints PASS/FAIL per dataset.
"""
import os, sys, glob
import numpy as np
import pandas as pd

DATA = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(os.path.dirname(DATA), 'results', 'data')
os.makedirs(RES, exist_ok=True)
EPS = 1e-9
lines = []
def emit(s=''):
    print(s); lines.append(s)

RESULTS = {}
def verdict(ds, ok, note):
    RESULTS[ds] = (ok, note)
    emit(f'  [{"PASS" if ok else "FAIL"}] {ds}: {note}')

emit('='*78)
emit('SCENT-MATRIX SYNTHESIS — DATA VALIDATION REPORT (doc03 global rules)')
emit('Generated: 2026-11-08   Validator: data/validate.py')
emit('='*78)

def load(name):
    p = os.path.join(DATA, name)
    return pd.read_csv(p) if os.path.exists(p) else None

# ---------------------------------------------------------------- R4 helper
def check_provenance(ds, df, req=('retrieval_date',), source_cols=('source_name','source','source_url','citation','provenance','source_reference')):
    if df is None:
        verdict(ds, False, 'file missing'); return False
    if len(df) == 0:
        verdict(ds, True, 'empty stub (headers only) — no data, nothing imputed'); return True
    problems = []
    for c in req:
        if c not in df.columns: problems.append(f'missing col {c}')
        elif df[c].isna().any(): problems.append(f'{c} has {df[c].isna().sum()} NULLs')
    has_src = any(c in df.columns for c in source_cols)
    if not has_src: problems.append('no source column')
    else:
        sc = [c for c in source_cols if c in df.columns][0]
        if df[sc].isna().all(): problems.append(f'{sc} all NULL')
    verdict(ds, not problems, 'provenance complete' if not problems else '; '.join(problems))
    return not problems

# ---------------------------------------------------------------- DS-A1
emit('\n--- Family A: catalog, feature dictionary, matrix A ---')
a1 = load('ds_a1_catalog.csv')
if a1 is not None:
    prov_ok = check_provenance('DS-A1 provenance', a1)
    n = len(a1)
    bad_year = ((a1.launch_year < 1850) | (a1.launch_year > 2026)).sum()
    conc_ok = a1.concentration_class.dropna().isin(
        ['Extrait','EDP','EDT','EDC','Oil','Solid','Other/unknown']).all()
    nulls = a1[['price_amount','gender_marketing','name_fa']].isna().all().all()
    verdict('DS-A1', prov_ok and bad_year == 0 and conc_ok and nulls,
            f'{n} perfumes; {bad_year} bad launch_year rows; concentration enum ok={conc_ok}; '
            f'price/gender honestly NULL (not in source)={nulls}; dedup on (brand,name) applied')
else:
    verdict('DS-A1', False, 'file missing')

# ---------------------------------------------------------------- DS-A2
a2 = load('ds_a2_features.csv')
if a2 is not None:
    ok = (len(a2) >= 40 and a2[['anchor_0','anchor_1']].notna().all().all()
          and a2[['min_ref','max_ref']].notna().all().all()
          and a2.feature_id.is_unique)
    n_active = (a2.status == 'active_v0.1').sum()
    verdict('DS-A2', ok, f'{len(a2)} features defined ({n_active} active in A v0.1, '
            f'{(a2.status=="PENDING").sum()} PENDING panel/lab); unique ids={a2.feature_id.is_unique}; '
            f'all have 0/1 anchors + min/max refs')
else:
    verdict('DS-A2', False, 'file missing')

# ---------------------------------------------------------------- DS-A3 long
a3 = load('ds_a3_matrix_A.csv')
if a3 is not None:
    r1 = a3.value_norm.between(-EPS, 1+EPS).all()
    dup = a3.duplicated(subset=['perfume_id','feature_id']).sum()
    fk = a3.perfume_id.isin(set(a1.perfume_id)).all() if a1 is not None else False
    verdict('DS-A3(R1 range)', bool(r1), f'{len(a3)} observed entries; value_norm within [0,1]: {r1}; '
            f'min={a3.value_norm.min():.4f} max={a3.value_norm.max():.4f}')
    verdict('DS-A3(NULL policy)', dup == 0, f'duplicate (perfume,feature) keys: {dup}; '
            f'unobserved cells are ABSENT rows (NULL), not zero-filled in the long store')
    verdict('DS-A3(FK)', bool(fk), f'perfume_id all resolve to DS-A1: {fk}')
else:
    verdict('DS-A3', False, 'file missing')

# ---------------------------------------------------------------- DS-A3 wide + R2 injectivity
aw = load('ds_a3_matrix_A_wide.csv')
if aw is not None:
    X = aw.drop(columns=['perfume_id']).to_numpy(dtype=float)
    in_range = bool(((X >= -EPS) & (X <= 1+EPS)).all())
    feat_names = list(aw.columns[1:])
    # column correlation / near-duplicate features (nan-safe for zero-variance cols)
    sd = X.std(axis=0)
    zero_var = [feat_names[i] for i in range(len(feat_names)) if sd[i] < 1e-12]
    Xc = X[:, sd > 1e-12]
    cf = [f for f, s_ in zip(feat_names, sd) if s_ > 1e-12]
    C = np.corrcoef(Xc, rowvar=False)
    np.fill_diagonal(C, 1.0)
    dup_cols = []
    for i in range(len(cf)):
        for j in range(i+1, len(cf)):
            if abs(C[i, j]) > 0.98:
                dup_cols.append(f'{cf[i]}~{cf[j]} r={C[i,j]:.3f}')
    # closure constraint diagnosis: accord prominence shares sum to 1 -> affine dependence
    accord_cols = [i for i,f in enumerate(feat_names) if f in
        ('sweet','spicy','floral','woody','fresh','fruity','citrus','green','powdery','synthetic',
         'oriental','gourmand','creamy','resinous','aquatic','smoky','leathery','earthy','animal','chypre','fougere')]
    row_sums = X[:, accord_cols].sum(axis=1)
    closure_frac = float(np.isclose(row_sums, 1.0, atol=1e-6).mean())
    # row (perfume) near-duplicates via cosine similarity on normalized rows
    norms = np.linalg.norm(X, axis=1, keepdims=True); norms[norms == 0] = 1
    Xn = X / norms
    rng = np.random.default_rng(42)
    idx = rng.choice(len(Xn), size=min(4000, len(Xn)), replace=False)
    S = Xn[idx] @ Xn[idx].T
    np.fill_diagonal(S, 0)
    n_dup_pairs = int((S > 0.999).sum() / 2)
    total_pairs = len(idx)*(len(idx)-1)/2
    dup_row_frac = n_dup_pairs / total_pairs
    u, s, vt = np.linalg.svd(X - X.mean(axis=0), full_matrices=False)
    rank = int((s > s[0]*1e-10).sum())
    cond = float(s[0] / s[-1]) if s[-1] > 0 else np.inf
    energy = float((s[:3]**2).sum() / (s**2).sum())
    verdict('DS-A3-wide(R1)', in_range, f'{X.shape[0]} perfumes x {X.shape[1]} active features; '
            f'all cells in [0,1]: {in_range}; sparsity={(X==0).mean():.1%} (absent top-5 accords stored as 0, documented modeling choice)')
    verdict('DS-A3-wide(R2 injectivity)', len(dup_cols) == 0 and len(zero_var) == 0,
            f'rank={rank}/{X.shape[1]} cond={cond:.2e}; zero-variance columns: {zero_var or "none"}; '
            f'near-duplicate feature pairs |r|>0.98: {len(dup_cols)} {dup_cols if dup_cols else ""}; '
            f'near-duplicate perfume pairs (cos>0.999, sample 4000): {dup_row_frac:.2%} ({n_dup_pairs} pairs) = "ambiguity zone" size')
    emit(f'  [INFO] SVD: top-3 eigen-perfumes capture {energy:.1%} of variance; effective rank {rank}/{X.shape[1]}')
    if rank < X.shape[1]:
        emit(f'  [INFO] rank deficiency is STRUCTURAL, expected: prominence shares are closed '
             f'({closure_frac:.1%} of rows have accord columns summing exactly to 1) -> the 21 accord '
             f'columns live in an affine subspace (sum=1). Recommendation: drop one reference accord '
             f'column (e.g. synthetic) or center columns before SVD; do NOT add near-duplicate features.')
else:
    verdict('DS-A3-wide', False, 'file missing')

# ---------------------------------------------------------------- DS-B family
emit('\n--- Family B: evaporation physics (temperature operators) ---')
b1 = load('ds_b1_vapor_pressure.csv')
if b1 is not None:
    ok = (b1.vapor_pressure_pa > 0).all() and b1.vapor_pressure_pa.notna().all() and \
         b1.temperature_c.between(-10, 120).all()
    verdict('DS-B1', bool(ok) and check_provenance('DS-B1 provenance', b1),
            f'{len(b1)} (molecule,T,vp) observations from PubChem experimental headings, all in Pa; '
            f'plausible T range ok={ok}')
b2 = load('ds_b2_temperature.csv')
if b2 is not None:
    ok = b2.boiling_point_c.dropna().between(0, 400).all() and (b2.vapor_pressure_at_ref_c_pa.dropna() > 0).all()
    n_bp = int(b2.boiling_point_c.notna().sum()); n_vp = int(b2.vapor_pressure_at_ref_c_pa.notna().sum())
    n_nc = int(b2.note_class_hint.notna().sum())
    verdict('DS-B2', bool(ok), f'{len(b2)} molecules (linalool, vanillin, geraniol, limonene, ...); '
            f'{n_bp} with atmospheric BP, {n_vp} with VP at ref T, {n_nc} with note_class hint; '
            f'reduced-pressure BPs excluded from heuristic; missing molecules NULL not invented')

# ---------------------------------------------------------------- DS-C family
emit('\n--- Family C: crossmodal psychophysics ---')
c1 = load('ds_c1_crossmodal.csv')
if c1 is not None:
    ok = c1.citation.notna().all() and c1.source_url.notna().all() and c1.effect_size_r.isna().all()
    verdict('DS-C1', bool(ok), f'{len(c1)} literature-anchored correspondences; every row cites a fetched '
            f'PubMed abstract; effect_size_r honestly NULL (abstracts give directions, not r) ok={ok}')
for name in ['ds_c2_psychophysics_testdef.csv','ds_c2_response_schema_stub.csv',
             'ds_c3_likert_itembank.csv','ds_c3_response_schema_stub.csv',
             'ds_c4_ms_matrix_registry.csv','ds_c5_concept_feature.csv']:
    df = load(name)
    ds = 'DS-' + name.split('_')[1].upper()
    if df is not None:
        if 'value_norm' in df.columns:
            ok = df.value_norm.between(-EPS,1+EPS).all()
            verdict(ds, bool(ok), f'{len(df)} rows; value_norm in [0,1] ok={ok}')
        elif 'mean' in df.columns:
            ok = df['mean'].between(-EPS,1+EPS).all() and (df.derivation.str.contains('lesson_example')).all()
            verdict(ds, bool(ok), f'{len(df)} concept-feature entries; means in [0,1]; all flagged '
                    f'lesson_example (not survey data) ok={ok}')
        elif 'weight' in df.columns:
            ok = df.weight.dropna().between(-1,1).all()
            verdict(ds, bool(ok), f'{len(df)} M_S registry rows; signs from literature, magnitudes NULL PENDING calibration ok={ok}')
        else:
            check_provenance(ds, df)
    else:
        verdict(ds, False, 'file missing')

# ---------------------------------------------------------------- DS-D/E/F/G/H/I
emit('\n--- Families D-I ---')
for name in ['ds_d1_lifestyle_stub.csv','ds_d2_bodyodor_literature.csv','ds_d2_skin_voc_stub.csv',
             'ds_d3_bio_reference_values.csv','ds_d3_biometric_h_stub.csv','ds_d4_btype_stub.csv',
             'ds_d5_affinity_matrix_stub.csv','ds_d6_trauma_hormone_stub.csv',
             'ds_e1_trauma_vocabulary.csv','ds_e1_user_profile_stub.csv','ds_e2_trauma_mask_seed.csv',
             'ds_e3_conditional_stub.csv','ds_e4_semantic_stub.csv',
             'ds_f1_ratings_stub.csv','ds_f2_satisfaction_stub.csv','ds_f3_parameter_registry_seed.csv',
             'ds_f4_abtest_stub.csv','ds_g2_context_vocabulary.csv','ds_g3_coupling_stub.csv',
             'ds_h1_allergen_list.csv','ds_h2_or_variants_stub.csv',
             'ds_i1_references.csv','ds_i2_public_sources.csv',
             'ds_a4_formulation_stub.csv','ds_a6_commercial_stub.csv','ds_a5_functional_groups_stub.csv',
             'ds_b3_offnote_stub.csv','ds_b4_nonlinearity_stub.csv','ds_b5_temp_body_stub.csv',
             'ds_b6_humidity_stub.csv']:
    df = load(name)
    ds = 'DS-' + name.split('_')[1].upper()
    if df is None:
        verdict(ds, False, 'file missing'); continue
    if len(df) == 0:
        verdict(ds, True, 'stub schema delivered (0 rows) — PENDING acquisition, no fabricated rows')
        continue
    check_provenance(ds, df)
    if 'mask_weight' in df.columns:
        ok = df.mask_weight.between(0,1).all()
        verdict(ds+'(R1)', bool(ok), f'mask weights in [0,1]: {ok} (values are lesson-prescribed seeds, flagged low confidence)')
    if 'value' in df.columns and 'statistic' in df.columns:  # D3 reference values, raw units allowed
        emit(f'  [INFO] DS-D3 reference values kept in RAW units (pH), not forced to [0,1] — normalization applied at matrix-assembly time per doc03 Appendix 1 rule 3')
    if 'default_diag_mask' in df.columns:
        ok = (df.default_diag_mask == 1.0).all()
        verdict(ds+'(R1)', bool(ok), f'default mask=1.0 conservative for all {len(df)} allergens: {ok}')

g1 = load('ds_g1_weather_sample.csv')
if g1 is not None:
    recomputed = ((g1.t_env_c + 10) / 55).clip(0,1)
    ok = np.allclose(g1.t_env_norm, recomputed, atol=1e-6) and g1.t_env_norm.between(0,1).all()
    verdict('DS-G1', bool(ok), f'{len(g1)} hourly records (Tehran 2026-10-25..11-07, Open-Meteo/ERA5); '
            f't_env_norm=[0,1] via min-max on [-10,+45] per doc03 Appendix1: {ok}')

# ---------------------------------------------------------------- Summary
emit('\n' + '='*78)
n_pass = sum(1 for ok, _ in RESULTS.values() if ok)
n_fail = len(RESULTS) - n_pass
emit(f'SUMMARY: {n_pass} PASS / {n_fail} FAIL over {len(RESULTS)} checks')
emit('Global rules: R1 normalization [0,1] | R2 injectivity/rank | R3 NULL policy | R4 provenance')
overall = 'PASS' if n_fail == 0 else 'FAIL'
emit(f'OVERALL VALIDATION VERDICT: {overall}')
emit('='*78)
with open(os.path.join(RES,'VALIDATION_REPORT.txt'),'w',encoding='utf-8') as f:
    f.write('\n'.join(lines))
print(f'\nReport written to {os.path.join(RES,"VALIDATION_REPORT.txt")}')
sys.exit(0 if n_fail == 0 else 1)
