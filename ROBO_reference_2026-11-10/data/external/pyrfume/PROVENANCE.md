# Provenance — external olfaction data
Fetched 2026-11-10 from the open pyrfume-data repository (github.com/pyrfume/pyrfume-data, main branch)
via raw.githubusercontent.com. License: the repository's own LICENSE (open data; see repo).

| file | source path in repo | role |
|---|---|---|
| leffingwell_leffingwell_data.csv | leffingwell/leffingwell_data.csv | PRIMARY fit set: 3,523 molecules x odor labels |
| leffingwell_molecules.csv / leffingwell_stimuli.csv | leffingwell/ | SMILES / metadata |
| keller_2016_behavior.csv (68MB raw trials) | keller_2016/ | DREAM challenge raw ratings |
| prediction_keller_2016.csv | prediction_targets/keller_2016.csv | DREAM aggregated targets (480 molecules x 22 descriptors) |
| prediction_arctander_1960.csv | prediction_targets/arctander_1960.csv | secondary archive (2,564 molecules) |
| goodscents_data_rw_*.csv (3 files) | goodscents/ | 27,567 molecules — reserved as an INDEPENDENT third validation set (L3 second) |

Raw-file check: `keller_2016_keller_2016_data.csv` is a stub (14 bytes) — the raw behavior.csv above is the real trial data; not used by the engine (aggregated targets used instead).
