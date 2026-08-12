# Digital Tumor / Closed Loop — v0.9.0

## Purpose
v0.9.0 tests whether spatial context adds predictive information to the CausaMyelo therapeutic state. It also establishes the first executable adaptive experiment loop.

## Spatial tissue representation
Each synthetic tumor context contains cell coordinates, cell identities and five continuous fields: antigen, oxygen, lactate, lipid and chemokine. `cell_cell_graph_edges.csv` stores a k=6 undirected nearest-neighbor graph.

## Context features
The spatial model receives the same candidate state and bulk composition features as the comparator plus topology/gradient features such as antigen heterogeneity, hypoxic fraction, tumor–APC contacts, tumor–vascular contacts, stromal barrier, antigen–APC colocalization and chemokine edge alignment.

## GMP migration
Treatment-conditioned migration features combine resilience and differentiated function with vascular accessibility, chemokine alignment, stromal barrier and hypoxic penalty. They are software constructs, not measured migration rates.

## Host APC interactions
A treatment-conditioned host-APC potential combines the CAR-Fc antigen-routing state with tumor–APC contact and antigen colocalization. It is kept separate from the synthetic outcome so it remains auditable.

## Prediction benchmark
Both comparator and spatial models are regularized multi-output models. The comparator sees cell-intrinsic candidate state plus global/bulk tumor composition. The spatial model adds topology, gradients, migration and host-APC features. Context IDs are never used as predictors.

## Closed loop
The active learner uses predicted spatial therapeutic score plus bootstrap-model disagreement. A selected experiment set is SHA-256 frozen before any selected outcomes are generated. Results are then written through the LIMS interchange format, validated on ingestion, and added to the posterior training set.

## Evidence semantics
“Prospective” means that outcomes are hidden until after the relevant model/candidate freeze in this synthetic benchmark. It does not mean a wet-lab prospective experiment has occurred.
