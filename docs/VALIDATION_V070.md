# v0.7.0 Validation Contract

## Exit criterion

**Prospective CAR-Fc designs improve host antigen routing without unacceptable inflammatory or off-target liability.**

## Prospective unit

Six synthetic donors are held out entirely from retrospective surrogate fitting. The candidate portfolio is frozen and hashed before the independent synthetic prospective oracle is called.

## Required gates

- at least four candidates frozen
- at least one prospective safe routing winner
- top-three mean routing gain vs strongest predefined baseline >= 0.018
- no retrospective/prospective donor overlap
- no prospective routing outcomes used during generation
- no prospective safety outcomes used during generation
- no predefined baseline outcomes used during generation
- no prospective winner exceeds mean inflammatory/off-target ceilings

## Winner definition

A frozen candidate must meet all of:

- mean Antigen Routing Score gain >= 0.025
- mean host-phagocyte recruitment gain >= 0.010
- mean cross-presentation gain >= 0.010
- safe-donor fraction >= 0.80
- mean inflammatory liability <= 0.34
- mean off-target liability <= 0.24

## Calibration limitation

The current synthetic surrogate reliably prioritizes safe winners in this benchmark, but prospective effect-size R² is weak for several tightly clustered optimized outputs. v0.7.0 therefore claims successful candidate prioritization under a synthetic prospective gate, **not calibrated quantitative prediction of biological effect size or risk**.

## Truth boundary

All release-gate values are deterministic synthetic software-validation quantities. They are not biological or clinical validation.
