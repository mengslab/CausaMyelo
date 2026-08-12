# CausaMyelo v0.9.0 LIMS / ELN interchange contract

This release provides **file-based interchange contracts**, not a live connection to any external laboratory information management system (LIMS) or electronic lab notebook (ELN).

## LIMS experiment contract
`lims_experiment_contract.csv` contains one frozen experiment per row with:
- `experiment_id`
- `context_id`
- `therapy_id`
- `status`
- `model_freeze_sha256`
- `acquisition_score`

## ELN manifest
`eln_experiment_manifest.json` contains the release contract version, experiment-freeze hash, and the selected experiments with model-based acquisition metadata.

## Result ingestion
`lims_results_ingested.csv` is the bundled synthetic result exchange file. `causamyelo.closed_loop.lims_eln.ingest_lims_results()` validates required identifiers and completion/failure status before posterior update.

Production adapters should map these stable fields into site-specific LIMS/ELN APIs while preserving experiment IDs and freeze hashes.
