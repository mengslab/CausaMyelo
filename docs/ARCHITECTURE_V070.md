# CausaMyelo v0.7.0 Architecture

```text
Dynamic Virtual GMP (v0.3)
        |
Causal Perturbation Engine (v0.4)
        |
Generative Metabolic Clock (v0.5)
        |
Generative CAR-GMP (v0.6)
        |
        v
Generative CAR-Fc (v0.7)
  |-- CAR architecture
  |-- Fc architecture
  |-- FcR interaction profile
  |-- linker geometry
  |-- glyco-state
  |-- receptor density
  |-- metabolic-clock context
  |-- host APC model
  |-- cross-presentation
  |-- endogenous T-cell activation
  |-- persistence
  |-- inflammation liability
  |-- off-target liability
        |
        v
Antigen Routing + Safety Gate
        |
        v
TherapeuticCandidate / Evidence Ledger
```

The top-level TherapeuticCandidate remains stable. v0.7 adds `generated_car_fc_candidates` rather than creating a separate CAR-Fc application object.
