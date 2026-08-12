# Reproducibility

1. Start from a clean clone/archive.
2. Use Python 3.10–3.13.
3. `sh run.sh --validate-stable` installs core app dependencies into `.venv` only when required.
4. Verify `release_manifest.json` before interpreting outputs.
5. Keep `data/demo`, `data/real` and `workspace/genai` separate.
6. Preserve model/checkpoint/source SHA-256 values for external backends.
7. Figures export with source/provenance metadata.
8. Candidate freezes and experiment handoffs are immutable computational records, not biological outcomes.
