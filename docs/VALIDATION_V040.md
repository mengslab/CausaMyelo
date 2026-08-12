# v0.4.0 Validation Contract

## Release question

Can an intervention-conditioned model predict completely withheld CRISPRi/a and pharmacologic intervention programs on held-out donors better than expression matching and nearest-neighbor baselines?

## Split

Two orthogonal holdouts are imposed:

- **donor holdout:** test donors never appear in fitting;
- **program holdout:** four complete intervention programs never appear in fitting.

The held-out programs include two unseen single interventions and two unseen combinations, with novel dose and/or timing specifications.

## Primary endpoints

- expansion fold change trajectory;
- differentiation score trajectory;
- resilience-index trajectory.

The model additionally predicts the other Dynamic Virtual GMP axes so recursive rollout is full-state.

## Baselines

### Expression matching

Nearest current-state match; intervention identity and graph semantics are ignored.

### Nearest intervention

Matches current state plus direct target descriptors, but does not use multi-hop causal graph propagation or cumulative composition/history encoding.

### Additive component

Linear additive model over state and direct component descriptors. This is retained as a stronger diagnostic comparator beyond the required release gate.

## Thresholds

- causal primary mean R² >= 0.45;
- gain versus expression matching >= 0.12;
- gain versus nearest neighbor >= 0.08;
- lower primary MAE than both required baselines;
- mean recursive counterfactual rollout R² >= 0.35;
- each unseen single and combination program must achieve per-program mean primary R² > 0.20;
- leakage audit must pass.

## Truth boundary

All bundled values are synthetic. The release validates implementation behavior only.
