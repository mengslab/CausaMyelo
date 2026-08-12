# Cycle 1 Real Longitudinal GMP Data Contract

Place a genuine measurement matrix at `data/real/cycle1/input/gmp_longitudinal.csv` or pass `--gmp-data`.

Required columns:
- `donor_id`
- `sample_id`
- `time_h`
- `condition`
- `expansion_fold`
- `lineage_fidelity`

Recommended columns include `differentiated_function`, MPO/redox measurements, IRE1A/XBP1, PERK/ATF4/CHOP, ATF6, NRF2, AMPK/mTOR, mitochondrial state, lipid stress, viability and colony capacity.

Minimum software freeze requirements:
- at least 3 donors;
- every donor has at least 2 distinct time points;
- required numerical fields contain valid values;
- the source file is hash-frozen.

For a scientifically credible experimental cycle, more donors/time points than the software minimum are strongly preferred. The minimum exists to exercise donor-aware splitting, not to define adequate biological power.
