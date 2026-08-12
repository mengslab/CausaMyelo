# Contributing to CausaMyelo

v1.1 uses a separation between the scientific Python core, the FastAPI application API, the React frontend, and external model adapters. Contributions should preserve this separation and the evidence boundary between software validation and biological/prospective validation.

Before opening a pull request:

```bash
pip install -e ".[app,dev]"
sh run.sh --validate-alpha --no-tests
python -m pytest -q
```

Do not add generated figures, runtime jobs, downloaded checkpoints, public-dataset matrices, or model databases to source control unless they are explicitly designated release fixtures. New real-data adapters must record provenance and hashes. Synthetic/demo data must never silently satisfy a real-data release gate.
