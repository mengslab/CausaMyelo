# CausaMyelo v1.1.0-beta — Baker GenAI Studio

## Purpose
v1.1.0-beta turns the v1.1 UI shell into an extensible generative-model execution studio. CausaMyelo owns project context, state-conditioning, job orchestration, provenance, candidate/evidence conversion and visualization. Third-party models remain isolated behind typed adapters and retain their own licenses, environments and checkpoints.

## Operational targets
### NA-MPNN
The reviewed user-supplied archive exposes `inference/run.py` and bundles the design and specificity checkpoints. CausaMyelo supports the upstream design/specificity command path, parameter preview, environment gating, run submission, output parsing, sequence/structure artifact registration and candidate/evidence conversion.

NA-MPNN is used only for its actual structure-conditioned nucleic-acid sequence-design / protein-DNA specificity capabilities. It is not labeled as a general promoter or enhancer generator.

### PLACER
The reviewed archive exposes `run_PLACER.py` and bundles `weights/PLACER_model_1.pt`. CausaMyelo supports upstream ensemble execution, `nsamples`, reranking, ligand/target-residue controls, structure/score parsing, 3D result viewing and candidate/evidence conversion.

PLACER output is computational conformational modeling, not measured binding affinity or therapeutic efficacy.

## Adapter-ready backends
- CA RFdiffusion — source adapter plus external diffusion/refinement checkpoint provisioning.
- RFdiffusion All-Atom — source adapter plus external paper weights and Apptainer/container runtime.
- RoseTTAFold All-Atom — source adapter plus external weights and sequence/template databases.

These models are not labeled `READY` until their resource gates are satisfied.

## Workflow
1. Open **Baker GenAI Studio**.
2. Discover a reviewed source archive or register an existing source tree.
3. Install/extract source into the isolated GenAI workspace.
4. Inspect checkpoint, runtime and environment readiness.
5. Create/activate the model environment or register a container/database resource.
6. Choose task and parameters.
7. Preview the exact upstream command.
8. Submit a persisted job.
9. Inspect logs/artifacts and, for structures, the local 3D viewer.
10. CausaMyelo validates the resulting record through `TherapeuticCandidate.genai_runs[]` and writes evidence to `evidence/genai_ledger.jsonl`.

## Validation boundary
The beta application integration can be validated even on a host lacking full third-party ML environments. In that state, actual execution is blocked rather than emulated. A `READY` badge requires source + checkpoint + environment/resource gates. The CausaMyelo biological platform remains `NOT_VALIDATED`.
