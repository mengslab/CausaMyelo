# Real-data onboarding

Real biological evidence belongs under `data/real/`, never `data/demo/`. Register every asset with provenance, lab/cohort identifiers, optional repository accession/DOI, local path, SHA-256 and status. Use `scripts/validate_real_data.py` to validate the core CSV contracts.

Required domains for the v1 gate are longitudinal GMP expansion/state data, CAR-GMP assays, CAR-Fc assays and spatial tumor measurements. Public metadata alone is `metadata_only` and does not count as ingested evidence.

Example:

```bash
python scripts/validate_real_data.py --domain gmp_longitudinal --file data/real/my_gmp_longitudinal.csv
```

After a file is validated, add it to `configs/evidence_bundle_v1.0.0.json` with `synthetic=false`, `status=ingested` or `validated`, a stable `asset_id`, `local_path`, and SHA-256.
