# Candidate Freeze and Evidence

`IntegratedDesignStudio.freeze()` builds a stable `TherapeuticCandidate`, validates it with Pydantic, writes the candidate JSON, hashes the frozen object and writes a separate computational experiment handoff.

The handoff always records:

- `experiment_status = COMPUTATIONAL_CANDIDATE_FREEZE_ONLY`;
- `wetlab_executed = false`;
- `prospective_validation = false`.

Session events are written to `evidence/design_studio_ledger.jsonl`. Completed Baker model evidence remains in `evidence/genai_ledger.jsonl` and can be linked into the same candidate object.
