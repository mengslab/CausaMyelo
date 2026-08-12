# Schema Changes — v0.5.0

The durable `TherapeuticCandidate` now includes `generated_metabolic_clock_programs` in addition to the v0.4 causal perturbation programs.

## GeneratedClockComponent

Each generated temporal component records:

- component ID;
- domain: UPR, redox, metabolic, or cytokine;
- action and target;
- modality;
- bounded synthetic dose-like value;
- start time and duration;
- continuous, pulsed, or sinusoidal schedule;
- period, pulse width, and phase.

## GeneratedMetabolicClockProgram

Records:

- program ID and status;
- component list;
- generation / parent provenance;
- predicted objectives;
- prospective synthetic objectives;
- simultaneous-improvement flag;
- model-freeze SHA-256;
- frozen-program and trajectory references;
- evidence IDs.

## Stable future fields

GMP state, metabolic clock, CAR, CAR-Fc, molecular interventions, Dynamic Virtual GMP, causal perturbations, prospective experiment, safety, and evidence remain in the same top-level object.

## v0.6.0 extension

`TherapeuticCandidate.generated_car_gmp_candidates[]` stores modular CAR design, expression control, metabolic-clock linkage, binder/structure adapter provenance, predicted and prospective synthetic outcomes, baseline gains, metabolic-state ablation reference, freeze hash and evidence IDs.
