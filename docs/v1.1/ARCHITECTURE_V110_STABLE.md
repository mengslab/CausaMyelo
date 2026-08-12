# v1.1.0 Stable Architecture

```text
React stable UI
  │
  ├── Production Dashboard / Platform Atlas / Validation & Evidence
  ├── Data Explorer / GSE150344 / GMP State
  ├── Integrated Design Studio / Publication Studio
  ├── Baker GenAI Studio / Model Registry / Jobs
  └── Projects
           │
FastAPI stable API
  ├── platform inventory and historical release reports
  ├── project/job stores
  ├── GSE150344 reference service
  ├── GenAIStudio + execution backends
  ├── IntegratedDesignStudio
  └── publication/export services
           │
CausaMyelo scientific core
  ├── v0.1 state
  ├── v0.2 clock
  ├── v0.3 Virtual GMP
  ├── v0.4 perturbation
  ├── v0.5 generative clock
  ├── v0.6 CAR-GMP
  ├── v0.7 CAR-Fc
  ├── v0.8 therapeutics
  └── v0.9 spatial/closed loop
           │
Evidence zones
  ├── data/demo      synthetic
  ├── data/real      real/public/prospective
  └── workspace/genai external runtime/GPU jobs
```

No data class is inferred from a filename alone. The UI receives explicit data/evidence labels through the platform inventory API.
