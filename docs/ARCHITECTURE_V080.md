# CausaMyelo v0.8.0 Architecture

```text
GMP Data / State Foundation          v0.1
             │
ER/UPR Metabolic Clock               v0.2
             │
Dynamic Virtual GMP                  v0.3
             │
Causal Perturbation Engine           v0.4
             │
Generative Metabolic Clock           v0.5
             │
Generative CAR-GMP                   v0.6
             │
Generative CAR-Fc                    v0.7
             │
             ▼
      GENERATIVE THERAPEUTICS         v0.8
             │
   ┌─────────┼──────────┐
   ▼         ▼          ▼
Small      Protein/   Regulatory
molecule   peptide    element
GenAI      GenAI      GenAI
   └─────────┼──────────┘
             ▼
      Combination composer
             ▼
       Schedule generator
             ▼
 Synth/manufacturability filters
             ▼
   CAR-Fc + Metabolic Clock
         conditioning
             ▼
       Virtual GMP surrogate
             ▼
   WHOLE-CELL STATE OBJECTIVE
             ▼
       candidate freeze
             ▼
 hidden synthetic prospective donors
             ▼
 property-only portfolio comparison
```

## Stable TherapeuticCandidate

v0.8 adds `generated_therapeutic_candidates` to the stable top-level object. Previous GMP state, clock, CAR, CAR-Fc, perturbation, virtual-cell, prospective experiment, safety and evidence fields remain intact.

## Separation of concerns

- generator: proposes abstract intervention designs
- adapter: represents local or external generative backend
- quality filter: feasibility only
- surrogate: predicts whole-cell state
- synthetic oracle: hidden prospective software-validation outcomes
- release gate: state improvement, not molecular property
- evidence ledger: records freeze and truth boundary

## Reproducibility

The bundled path requires only NumPy, pandas, scikit-learn, Pydantic and joblib. External generative models are optional contracts and do not affect the offline release gate.
