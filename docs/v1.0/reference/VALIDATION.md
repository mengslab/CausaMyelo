# Stable Reference Component Validation

The component gate is narrower than the v1 platform gate.

Required for `REAL_GMP_REFERENCE_BUILT`:
- real GSE150344 H5 materialized;
- source SHA-256 frozen;
- explicit sample-map confirmation;
- reference model artifact frozen;
- fresh-cell holdout balanced accuracy >= 0.70;
- SCF/2i transfer consistency: >= 0.50 of expanded cells top-1 assigned to GMP;
- expanded cells excluded from training.

Not established:
- donor holdout;
- external cohort validation;
- longitudinal trajectory prediction;
- unseen intervention generalization;
- prospective CAR-GMP or CAR-Fc validation.
