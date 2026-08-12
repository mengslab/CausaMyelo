# CausaMyelo v1.1.0 — Stable GitHub Research Platform

CausaMyelo is a UI-first research platform for AI-guided engineering of renewable myeloid cell therapies. v1.1.0 consolidates the complete v0.1→v1.1 software lineage into one React/FastAPI application: GMP state, ER/UPR metabolic clock, Dynamic Virtual GMP, causal perturbation, generative metabolic programs, CAR-GMP, CAR-Fc, generative therapeutics, Digital Tumor/closed loop, the strict v1 evidence gate, GSE150344 real-data reference/transfer, Baker GenAI Studio, Integrated Therapeutic Design Studio and Publication Studio.

> **Application framework:** `STABLE` when `sh run.sh --validate-stable` passes.  
> **Biological therapeutic platform:** `NOT_VALIDATED` until the separate strict prospective v1.0 evidence criteria are genuinely satisfied.

## Start

```bash
unzip CausaMyelo_v1.1.0_Stable_GitHub_Research_Platform.zip
cd causamyelo_v1.1.0
sh run.sh
```

The browser UI starts by default. The frontend is self-contained, fingerprinted and CDN-free.

Useful modes:

```bash
sh run.sh --no-browser
sh run.sh --port 9000
sh run.sh --headless
sh run.sh --validate-stable
sh run.sh --backend-smoke
sh run.sh --genai-status
```

## Stable UI

The stable application includes:

- **Home** — current project and truth boundary;
- **Production Dashboard** — platform-wide release/data/backend summary and stable figure gallery;
- **Platform Atlas** — every release from v0.1.0 through v1.1.0, with original evidence class and release metrics;
- **Design Studio** — integrated no-code therapeutic design/Pareto/freeze workflow;
- **Data Explorer** — bundled synthetic demos, real/public GSE150344 and future real/prospective contracts clearly separated;
- **GSE150344 Explorer** and **GMP State** — real public state/reference workflow;
- **Baker GenAI Studio** — NA-MPNN, PLACER, CA RFdiffusion, RFdiffusion All-Atom and RFAA adapters;
- **Model Registry** — CausaMyelo + external model readiness;
- **Validation & Evidence** — stable release gate, historical synthetic gates and real backend smoke results;
- **Publication Studio** — vector/PDF/600-dpi exports with source data and provenance;
- **Projects** and **Jobs** — persistent user workspaces and atomic file-backed execution records.

## Evidence classes are never mixed

```text
data/demo/        bundled deterministic synthetic benchmarks
    ↓
SYNTHETIC SOFTWARE VALIDATION ONLY

 data/real/       real/public/user/prospective evidence zone
    ├── GSE150344        REAL PUBLIC CROSS-SECTIONAL REFERENCE
    └── cycle1/...       FUTURE REAL LONGITUDINAL/PROSPECTIVE DATA

 workspace/genai/ external model/runtime jobs
    ↓
GPU / CONTAINER / SLURM EXECUTION EVIDENCE
```

Synthetic v0.x benchmarks can remain useful for regression, UI demonstration and algorithmic validation, but they can never satisfy a real/prospective biological criterion. GSE150344 is a real public GMP-state reference, but it is not longitudinal and does not trigger the Cycle-1 temporal/metabolic freeze.

## Historical integrated modules

| Release | Module | Evidence class |
|---|---|---|
| v0.1 | GMP Data & State Foundation | synthetic |
| v0.2 | ER/UPR Metabolic Clock | synthetic |
| v0.3 | Dynamic Virtual GMP | synthetic |
| v0.4 | Causal Perturbation Engine | synthetic |
| v0.5 | Generative Metabolic Clock | synthetic prospective semantics |
| v0.6 | Generative CAR-GMP | synthetic prospective semantics |
| v0.7 | Generative CAR-Fc | synthetic prospective semantics |
| v0.8 | Generative Therapeutics | synthetic prospective semantics |
| v0.9 | Digital Tumor / Closed Loop | synthetic prospective semantics |
| v1.0 | Strict prospective validation gate | real-evidence gate |
| v1.0 ref | GSE150344 GMP-state reference | real public data |
| v1.1 alpha | React/FastAPI UX + Publication Studio | software validation |
| v1.1 beta | Baker GenAI Studio | external backend integration |
| v1.1 rc | Integrated Therapeutic Design Studio | software/browser validation |
| **v1.1 stable** | **GitHub Research Platform** | **stable application validation** |

The **Platform Atlas** reads the original machine-readable release reports and displays their key metrics without reclassifying synthetic results as real evidence.

## Baker/IPD model integration

v1.1.0 retains typed adapters for:

- **NA-MPNN** — structure-conditioned nucleic-acid design/specificity;
- **PLACER** — protein–ligand conformational/interaction ensemble prediction;
- **CA RFdiffusion** — resource-gated backbone/motif generation adapter;
- **RFdiffusion All-Atom** — external container/GPU-gated all-atom generation adapter;
- **RoseTTAFold All-Atom** — external checkpoint/database/GPU-gated structure-prediction adapter.

CausaMyelo does **not** redistribute the upstream source archives, checkpoints or large databases. The Model/Environment Manager discovers or registers them locally and records hashes/readiness independently.

### Stable backend smoke definition

`sh run.sh --backend-smoke` invokes the actual supplied upstream entrypoints where available and verifies the bundled upstream checkpoints. This is a real integration smoke test, **not full neural inference** unless the report explicitly says `full_inference_executed=true`.

The bundled release report therefore distinguishes:

- `ENTRYPOINT_SMOKE_PASS`;
- `ENTRYPOINT_REACHED_ENVIRONMENT_BLOCKED`;
- full inference execution.

## Deployment

### Native

Python 3.10–3.13 is supported by the core package definition.

```bash
sh run.sh
```

### Docker

```bash
docker build -t causamyelo:1.1.0 .
docker run --rm -p 8765:8765 -v "$PWD/workspace:/opt/causamyelo/workspace" causamyelo:1.1.0
```

or:

```bash
docker compose up --build
```

The core image intentionally excludes CUDA-heavy Baker/IPD dependencies.

### Slurm / GPU

See `slurm/README.md` and the supplied `.sbatch` templates. The GenAI execution layer keeps core UI state separate from backend-specific Conda/container environments.

## Reproducibility

Every stable distribution includes:

- immutable `release_manifest.json` with SHA-256, bytes and file mode;
- frozen historical release reports;
- data-class labels;
- candidate/report/figure provenance;
- stable frontend asset manifest;
- machine-readable backend smoke report;
- application release gate;
- complete regression tests;
- GitHub CI configuration.

Run:

```bash
python scripts/verify_release_manifest.py
sh run.sh --validate-stable
```

## Publication-grade plotting

The stable platform ships both interactive application views and publication bundles. `reports/v1.1/stable/figures/` contains stable release/evidence/architecture atlases in:

```text
SVG
PDF
PNG 600 dpi
```

Design Studio and Publication Studio additionally export figure source data, figure specs, captions and provenance.

## Repository structure

```text
causamyelo/
├── app_v110/          FastAPI services + stable platform atlas
├── design_studio/     integrated Pareto/candidate workflow
├── genai/             Baker/IPD adapters and execution layer
├── gmp_reference/     GSE150344 reference/transfer
├── state/ clock/ dynamics/ virtual_gmp/
├── perturb/ generative/ car_gmp/ car_fc/
├── therapeutics/ spatial/ closed_loop/
└── evidence/

frontend/              local React application
configs/               release/evidence configuration
 data/demo/            synthetic demo datasets
 data/real/            real/public/prospective contracts
reports/               historical and current validation outputs
examples/              example candidates/projects/publication/design sessions
screenshots/           stable UI screenshots
docker/                container profile documentation
slurm/                 Slurm templates
docs/v1.1/             architecture, API, tutorials, validation, deployment
.github/workflows/      GitHub CI
```

## Tutorials

1. `docs/v1.1/tutorials/01_GETTING_STARTED.md`
2. `docs/v1.1/tutorials/02_GSE150344_AND_PUBLICATION.md`
3. `docs/v1.1/tutorials/03_DESIGN_STUDIO.md`
4. `docs/v1.1/tutorials/04_BAKER_GENAI_RUNTIME.md`
5. `docs/v1.1/tutorials/05_REPRODUCIBILITY_AND_EVIDENCE.md`

## Validation

```bash
sh run.sh --validate-stable
```

Stable validates the **application/research-platform contract**: consolidated modules, data/evidence separation, UI, browser workflow, plotting, documentation, deployment profiles, adapters, backend smoke harness, provenance and reproducibility.

It does **not** upgrade the biological platform to `VALIDATED`. That remains dependent on real longitudinal GMP data, real unseen perturbation validation, prospective metabolic/CAR-GMP/CAR-Fc experiments, donor and tumor-context holdouts, calibrated uncertainty, ≥2 closed-loop cycles, external replication and explicit negative-result reporting.
