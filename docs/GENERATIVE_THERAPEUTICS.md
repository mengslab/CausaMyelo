# Generative Therapeutics — v0.8.0

## Purpose

v0.8.0 asks a different question from v0.4.0 causal perturbation prediction:

> Given a frozen CAR/CAR-Fc design, a metabolic-clock state and a donor context, what abstract therapeutic intervention program should be generated to improve the complete Virtual GMP therapeutic state?

The bundled implementation is a software-validation framework. It deliberately avoids generating real chemical structures or biological sequences.

## Generative object

A therapeutic design contains:

```text
TherapeuticDesign
├── parent_car_fc_id
├── metabolic_program_id
└── components[]
    ├── modality
    ├── variant_id
    ├── target_axis
    ├── direction
    ├── strength
    ├── start_h
    ├── duration_h
    ├── schedule_type
    ├── period_h
    ├── pulse_width_h
    └── phase_h
```

The three modalities are abstract:

1. `small_molecule`
2. `protein`
3. `regulatory_element`

`protein` covers the software contract for protein or peptide design; no amino-acid sequence is generated.

## Conditioning state

The surrogate and generator can condition on:

- frozen CAR-Fc architecture
- CAR receptor architecture inherited from v0.6/v0.7
- metabolic-clock state
- GMP/donor resilience
- donor mitochondrial state
- stress liability
- host innate receptivity
- host APC context
- host T-cell receptivity
- inflammatory/off-target susceptibility

## Whole-cell objective

The generative score uses predicted Virtual GMP state variables:

- expansion
- lineage fidelity
- differentiated function
- antigen routing
- resilience
- manufacturing fitness
- inflammatory liability
- off-target liability

The generator uses a safety-penalized multi-objective score with an explicit balanced-state term. Molecular/property scores are excluded from the efficacy objective.

## Small-molecule layer

`LocalSmallMoleculeGenAIAdapter` generates/assesses abstract scaffold identifiers and returns software proxies for:

- docking/property quality
- synthesizability
- selectivity
- component liability

No SMILES, graph, coordinates, synthesis route or binding affinity is generated.

## Protein/peptide layer

`LocalProteinGenAIAdapter` operates on abstract protein/peptide format identifiers and returns software proxies for:

- interface quality
- stability
- manufacturability
- expression burden

No amino-acid sequence, fold or atomistic complex is generated.

## Regulatory-element layer

`LocalRegulatoryGenAIAdapter` operates on abstract regulatory architecture identifiers and returns software proxies for:

- state specificity
- manufacturability
- expression burden
- temporal control

No nucleotide sequence is generated.

## Combination and schedule generation

The evolutionary generator searches 1–3 component combinations. Every component can be continuous, pulsed or sinusoidal and can include 12-h or 24-h timing parameters. The software therefore searches intervention identity **and** temporal ordering.

## Hard filters

A design is ineligible for whole-cell freezing if it violates the synthetic software thresholds for:

- small-molecule synthesizability
- protein manufacturability
- regulatory manufacturability
- schedule feasibility
- combination complexity
- component liability

The filters are feasibility gates; passing them does not imply biological efficacy.

## Property-only comparator

A second portfolio is frozen at the same time as the whole-cell portfolio. It selects the highest aggregate molecular/property scores among candidates passing the same feasibility filters.

Both portfolios are then evaluated on hidden synthetic prospective donors. This creates the core v0.8 falsification test:

> Does selecting by whole-cell state add value beyond selecting by molecular/property quality alone?

In the bundled benchmark, yes.

## External backends

The adapter manifest reserves interfaces for external molecular, protein and regulatory generators. These are not bundled in v0.8.0 and are not required for `sh run.sh`.

## Limitations

- synthetic outcomes only
- no real molecular structures or sequences
- no laboratory synthesis/manufacturing prediction
- no experimentally calibrated safety
- no claim of biological efficacy
- prospective surrogate effect-size calibration is weak under optimization shift
