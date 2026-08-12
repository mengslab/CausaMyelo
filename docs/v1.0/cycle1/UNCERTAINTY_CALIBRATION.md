# Cycle 1 Uncertainty Calibration

The real temporal model computes split-conformal residual quantiles from a donor held out from model fitting when the data contain enough donors. This is internal calibration evidence for future-state prediction.

The prospective Cycle 1 gate is stricter. It will not claim calibrated intervention uncertainty unless the preregistration contains frozen numerical predictions **and frozen predictive intervals** that can be scored against subsequently ingested real outcomes.

Therefore, directional-only preregistration correctly produces `calibrated_uncertainty=false`. This is intentional: the platform must not infer a calibration claim from retrospective residuals alone.
