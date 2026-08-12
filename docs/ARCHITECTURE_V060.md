# CausaMyelo v0.6.0 Architecture

v0.6.0 adds a CAR-GMP branch without changing the stable `TherapeuticCandidate` top-level object.

```text
TherapeuticCandidate
├── gmp_state
├── metabolic_clock
├── car
├── car_fc
├── molecular_interventions
├── virtual_cell
├── perturbation_programs
├── generated_metabolic_clock_programs
├── generated_car_gmp_candidates      # v0.6.0
│   ├── binder_id
│   ├── hinge_id
│   ├── transmembrane_id
│   ├── signaling_id
│   ├── promoter_id
│   ├── expression_scale
│   ├── metabolic_program_id
│   ├── protein_binder_adapter
│   ├── structure_prediction
│   ├── predicted outcomes
│   ├── prospective synthetic outcomes
│   ├── baseline gains
│   └── model freeze / evidence refs
├── prospective_experiment
├── safety
└── evidence_ids
```

## Runtime flow

1. import frozen v0.5 metabolic-clock programs;
2. construct retrospective modular CAR-GMP library;
3. fit a state-conditioned multitrait surrogate;
4. generate and mutate modular CAR architectures;
5. score candidate performance across held-out donor baseline states without accessing outcomes;
6. freeze the selected candidate set;
7. query the independent synthetic outcome oracle;
8. compare with predefined receptor baselines;
9. ablate optimized metabolic state to baseline state;
10. write evidence, model registry, schema and reports.
