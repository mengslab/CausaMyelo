# CausaMyelo v0.4.0 Release Notes

## Added

- `PerturbationComponent` / `PerturbationProgram` contracts;
- CRISPRi, CRISPRa, pharmacology;
- combination, dose, start/duration and pulse scheduling;
- signed causal graph;
- GEARS-style graph adapter contract;
- TxPert-style history adapter contract;
- full-state causal perturbation predictor;
- unseen-intervention benchmark;
- expression-matching, nearest-neighbor and additive baselines;
- recursive counterfactual rollout;
- causal graph attribution export;
- perturbation fields in `TherapeuticCandidate`;
- v0.4.0 dashboard tabs;
- dedicated leakage/release tests.

## Release gate

PASS on the bundled deterministic synthetic benchmark. See `reports/v0.4.0_exit_criterion.json`.

## Known limitations

- synthetic perturbation truth only;
- no real CRISPR/pharmacology dataset bundled yet;
- no actual GEARS or TxPert backend/checkpoint bundled;
- graph topology/weights are synthetic priors;
- no PK/PD model beyond prescribed dose/timing histories;
- no prospective experimental validation;
- no claim of calibrated intervention uncertainty in v0.4.0.
