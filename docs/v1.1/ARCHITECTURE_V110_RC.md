# Architecture — v1.1.0-rc

```text
React Design Studio
        │
        ▼
FastAPI /api/design/*
        │
        ▼
IntegratedDesignStudio
├── DesignCatalog cache
├── GSE150344 state context
├── CAR/CAR-Fc frozen catalogs
├── GenAIStudio linkage
├── whole-cell objective
├── Pareto audit
├── TherapeuticCandidate validation
├── candidate/experiment freeze
├── publication figure gallery
├── report generator
└── evidence/provenance
```

The Baker model execution service remains isolated from the web server worker. The RC consumes completed GenAI run records through the beta contract rather than importing third-party model code into the Design Studio.
