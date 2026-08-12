# Reproducible deployment

Supported entry point:

```bash
sh run.sh
```

The run exports the schema, inventories real-data assets, runs the full test suite, evaluates the strict validation gate, writes the readiness matrix and records the Python/platform environment. `sh run.sh --require-validated` additionally returns a non-zero status when the biological v1 gate is not satisfied.

`sh run.sh --no-tests` is a diagnostic shortcut and intentionally does not satisfy the reproducible-deployment criterion.
