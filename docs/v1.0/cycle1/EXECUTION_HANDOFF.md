# Wet-lab Execution Handoff

Once the real GMP dataset and model are frozen, CausaMyelo writes:
- `integrations/cycle1/cycle1_lims_experiment_contract.csv`
- `integrations/cycle1/cycle1_eln_manifest.json`
- `reports/v1.0/cycle1/cycle1_preregistration.json`
- `reports/v1.0/cycle1/cycle1_experiment_freeze.json`

These are interchange artifacts, not evidence that a LIMS/ELN or laboratory robot is connected. The laboratory must assign donors, exact interventions, batch metadata, QC rules, and assay-specific parameters in its controlled system.

After execution, export a result matrix matching `data/real/cycle1/results/cycle1_results.template.csv` and rerun `sh run.sh`.
