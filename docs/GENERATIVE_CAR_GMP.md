# Generative CAR-GMP — v0.6.0

## Design object

A CAR-GMP candidate is represented as:

`binder + hinge + transmembrane + signaling + promoter + expression_scale + metabolic_program_id`.

The metabolic program points to a frozen v0.5.0 Generative Metabolic Clock state. This makes receptor ranking conditional on progenitor UPR/metabolic context rather than receptor-only.

## Search objective

The bundled generator uses a balanced maximin objective over two primary outputs:

- manufacturing fitness;
- differentiated myeloid function.

The search penalizes candidates that optimize one axis while sacrificing the other.

## Protein/binder layer

`LocalBinderFeatureAdapter` converts synthetic reference binder IDs into a four-dimensional feature representation: affinity, specificity, stability, and developability. External protein-language, binder-generation, and structure backends are represented by explicit non-bundled adapter contracts.

No protein or CAR sequence is generated in the bundled demo.

## Structure layer

`LocalStructureProxy` produces deterministic software-level fold confidence, interface confidence, steric risk, and aggregation risk from abstract modular design features. It is intentionally labeled `biological_structure_prediction=false`.

This allows the software contract and downstream scoring path to be exercised offline without misrepresenting a heuristic proxy as an atomistic structure model.

## Expression optimization

The generator searches promoter class and a continuous expression scale. The synthetic oracle includes an expression optimum plus tonic-signaling and metabolic-burden penalties, forcing a manufacturing/function tradeoff.

## Metabolic-state conditioning

CAR performance is conditioned on:

- resilience;
- adaptive UPR;
- terminal UPR;
- mitochondrial reserve;
- lipid stress;
- clock coherence.

The release also performs a same-receptor ablation in which the optimized frozen metabolic state is replaced with `CLOCK-BASELINE`.

## Truth boundary

All values are deterministic synthetic benchmark quantities. The module is a software architecture and validation scaffold, not evidence for a biological CAR design or experimental protocol.
