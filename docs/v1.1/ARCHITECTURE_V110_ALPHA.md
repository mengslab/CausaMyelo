# Architecture — v1.1.0-alpha

```text
Browser
  └─ React 18 shell
       ├─ Home
       ├─ Projects
       ├─ Data Explorer
       ├─ GSE150344
       ├─ GMP State
       ├─ Model Registry
       ├─ Jobs
       └─ Publication Studio
            ↓ REST
FastAPI
  ├─ project store
  ├─ real-data registry
  ├─ GMP reference status
  ├─ model registry
  ├─ file-backed job manager
  └─ publication exporter
            ↓
CausaMyelo scientific Python core
```

Heavy generative-AI runtimes are deliberately not executed inside the FastAPI process. The Model Registry exposes planned Baker/IPD adapters for beta, where isolated local/container/Slurm execution profiles will be added.
