# Calibrated uncertainty

The default v1 gate expects nominal 90% predictive intervals with observed coverage between 85% and 95% on real held-out data **and** an explicit distribution-shift evaluation. These defaults are configurable validation-policy thresholds, not biological constants.

Calibration evidence must be generated after model freeze and must identify the evaluated cohort/context. Synthetic conformal coverage from earlier releases is retained as software evidence but does not satisfy v1.0.
