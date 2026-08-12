# Architecture — CausaMyelo v1.1.0-beta

```text
Browser (vendored React runtime)
│
├── Home / Projects / Data / GSE150344 / GMP State
├── Baker GenAI Studio
├── Model Registry / Jobs / Publication Studio
└── local PDB canvas viewer
        │ REST
        ▼
FastAPI
├── ProjectStore
├── JobManager (atomic JSON persistence)
├── GenAIStudio
│   ├── EnvironmentManager
│   ├── ExecutionEngine
│   ├── GenAIEvidenceLedger
│   └── GenAIAdapter registry
├── GSE150344 reference services
└── Publication services
        │
        ▼
GenAIAdapter contract
├── NA-MPNN ─────────────┐
├── PLACER ──────────────┤ operational integration targets
├── CA RFdiffusion ──────┤
├── RFdiffusion All-Atom ┤ adapter/resource-gated
└── RoseTTAFold All-Atom ┘
        │
        ▼
ExecutionEngine
├── local current Python
├── Conda/Mamba
├── Apptainer/Singularity
├── Docker
└── Slurm
        │
        ▼
upstream outputs
├── structures
├── sequences
├── scores
└── logs
        │
        ▼
TherapeuticCandidate.genai_runs[] + evidence/genai_ledger.jsonl
```

## Design principles
1. The FastAPI process does not import third-party ML stacks directly.
2. Every backend has independent source/checkpoint/environment readiness.
3. Heavy jobs execute out-of-process and are persisted through the job queue.
4. Upstream source/checkpoints remain third-party assets and are not redistributed in the CausaMyelo ZIP.
5. Molecular scores are never promoted automatically to whole-cell therapeutic efficacy.
6. Application integration validation and biological prospective validation remain separate.
