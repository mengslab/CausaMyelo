# Causal Perturbation Engine — v0.4.0

## Objective

The v0.4.0 engine learns intervention-conditioned state transitions on top of the v0.3 Dynamic Virtual GMP. An intervention is represented as a composable program rather than a categorical treatment label.

## Perturbation program

Each component records:

- modality: CRISPRi, CRISPRa, or pharmacology;
- target;
- activation/inhibition direction;
- dose;
- start time;
- duration;
- continuous/pulsed/sinusoidal schedule;
- period, pulse width, and phase when applicable.

Combination programs are simply lists of components, avoiding a separate combination-specific schema.

## Causal graph

The bundled signed graph links MPO/redox, IRE1α-XBP1, PERK-ATF4-CHOP, ATF6, NRF2, AMPK/mTOR, mitochondrial, lipid, resilience, expansion, and differentiation nodes. Direct perturbation stimuli are propagated through signed multi-hop paths to form transparent graph-conditioned features.

The graph is a synthetic prior for software validation. It is not claimed as an experimentally learned causal network.

## Adapter layer

### GEARS-style adapter

Produces a signed graph-propagated target embedding. The contract is designed so a future external GEARS-compatible backend can replace the bundled graph encoder.

### TxPert-style adapter

Encodes intervention composition, modality, dose, start time, schedule class, direct exposure, and cumulative exposure history. The contract is designed for future substitution with a TxPert-compatible backend.

Neither adapter is the external model itself.

## Dynamic model

The predictor consumes:

1. current 16-axis Dynamic Virtual GMP state;
2. signed graph embedding;
3. dose/timing/history representation;
4. baseline-derived donor latent variables;
5. irregular interval length;
6. 12-h and 24-h phase covariates.

It predicts the state delta for all 16 axes. Recursive counterfactual rollout therefore updates the complete state vector at each step.

## Generalization benchmark

Programs are held out by intervention identity, not merely individual rows. Test donors are also absent from training. The withheld set contains unseen single interventions, new dose/timing regimes, and new combinations.

Required comparators:

- expression/state matching;
- nearest-neighbor matching with direct intervention descriptors.

Additional comparator:

- additive linear component model.

## Causal attribution

`reports/causal_graph_attributions.csv` reports the strongest signed graph-propagated nodes for each withheld intervention. These are model-prior attributions, not experimental causal discoveries.
