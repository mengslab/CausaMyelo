# CausaMyelo v0.9.0 Architecture

```text
v0.8 frozen therapeutic candidates
             │
             ▼
     Spatial Tumor Context
     ├─ cells + coordinates
     ├─ kNN cell-cell graph
     ├─ antigen gradient
     ├─ oxygen gradient
     ├─ lactate gradient
     ├─ lipid gradient
     └─ chemokine gradient
             │
      ┌──────┴──────┐
      ▼             ▼
GMP migration    Host APC model
      └──────┬──────┘
             ▼
   Spatial response model
             │
     prospective comparison
             │
             ▼
     Active-learning pool
             │
   prediction + uncertainty
             │
             ▼
      experiment freeze
             │
        LIMS / ELN
             │
       result ingestion
             │
       posterior update
             │
             ▼
        Evidence ledger
```

The cell-intrinsic comparator uses the same therapy variables and global tumor composition but is denied graph topology, gradient heterogeneity and treatment-conditioned spatial interaction features.
