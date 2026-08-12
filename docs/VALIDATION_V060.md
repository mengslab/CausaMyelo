# v0.6.0 Validation Contract

## Primary question

Can CausaMyelo generate or prioritize CAR-GMP candidates that outperform predefined receptor baselines across both manufacturing fitness and differentiated-cell function on unseen donors?

## Data split

- 18 retrospective synthetic donors are used for surrogate training.
- 6 synthetic donors are held out from all model fitting and generative outcome access.
- Prospective synthetic outcomes are queried only after the frozen candidate manifest is serialized and SHA-256 hashed.

## Baselines

Three predefined receptor baselines are evaluated in the prospective synthetic phase. For each donor, generated candidates are compared against the strongest baseline independently for manufacturing and differentiated function.

## Candidate gate

A candidate passes the joint gate when mean held-out-donor gains satisfy:

- manufacturing gain ≥ 0.025;
- differentiated-function gain ≥ 0.025;
- positive joint gain in at least 67% of held-out donors.

## Release-level gates

All must pass:

1. at least four candidates frozen;
2. at least one candidate passes the joint gate;
3. the top-three generated portfolio has a minimum-axis mean gain ≥ 0.015 versus best predefined baselines;
4. same-receptor metabolic-state ablation shows a mean minimum-axis benefit ≥ 0.008;
5. retrospective/prospective donor overlap is zero and prospective outcomes/baseline outcomes are not used for generation.

## Structure truthfulness

The local structure component is a deterministic proxy and not a biological 3D structure predictor. External protein/binder/structure backends are not bundled.

## Interpretation

This is model-freeze-before-outcome validation in a deterministic synthetic environment. It is not prospective biological validation, manufacturing evidence, efficacy evidence, safety evidence, or a clinical claim.
