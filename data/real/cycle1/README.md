# CausaMyelo v1.0 Experimental Cycle 1 real-data zone

Only real, non-synthetic laboratory measurements belong here.

## 1. Longitudinal GMP matrix
Copy a real measurement table to:

`data/real/cycle1/input/gmp_longitudinal.csv`

Use `gmp_longitudinal.template.csv` as the contract. At minimum, Cycle 1 requires donor_id, sample_id, time_h, condition, expansion_fold and lineage_fidelity. Every donor must have at least two time points and at least three donors are required to create a donor-aware model freeze.

## 2. Wet-lab results
After the model and experiment packet are frozen and the prespecified batch is executed, place the complete results file at:

`data/real/cycle1/results/cycle1_results.csv`

All rows must be retained. `outcome_status` accepts success, negative, no_effect, failed_assay, toxicity, off_target, manufacturing_failure, or other.

## Truthfulness rule
**GSE150344** is a verified public real single-cell GMP-state reference under `public_reference/`. It is not a longitudinal time-course dataset, so even after its processed H5 is downloaded it cannot substitute for `input/gmp_longitudinal.csv`. It may be used to anchor/validate GMP identity and SCF/2i-expanded-cell state, while the temporal/metabolic Cycle 1 freeze remains dependent on a genuine longitudinal measurement matrix.
