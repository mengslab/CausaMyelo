# Release notes — v1.1.0-beta

## Added
- Baker GenAI Studio workspace in the React/FastAPI UI.
- Common `GenAIAdapter` API.
- NA-MPNN operational integration path.
- PLACER operational integration path.
- CA RFdiffusion adapter.
- RFdiffusion All-Atom adapter.
- RoseTTAFold All-Atom adapter.
- source/checkpoint/environment/container/database manager.
- local/Conda/Apptainer/Docker/Slurm execution abstraction.
- persisted GenAI job queue and environment-blocked state.
- local interactive PDB viewer.
- stable `TherapeuticCandidate.genai_runs[]` and GenAI evidence ledger.
- exact upstream package contract audit for the five user-supplied archives.

## Preserved
- alpha.3 cache-safe/fingerprinted local frontend runtime.
- GSE150344 real GMP-state reference workflow.
- Publication Studio and project system.
- strict separation of application validation from biological validation.

## Truthfulness
NA-MPNN and PLACER source/entrypoint/checkpoint contracts were reviewed from the user-supplied archives. The release-build host did not contain their complete upstream inference dependencies, so full neural inference during packaging is not claimed. The UI blocks execution until runtime readiness is satisfied.
