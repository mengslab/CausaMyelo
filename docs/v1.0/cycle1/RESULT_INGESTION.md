# Cycle 1 Result Ingestion

Real results are accepted from `data/real/cycle1/results/cycle1_results.csv` or `--results` only after a real model and experiment freeze exist.

Required result columns:
- `experiment_id`
- `arm_id`
- `donor_id`
- `outcome_status`

Allowed statuses:
`success`, `negative`, `no_effect`, `failed_assay`, `toxicity`, `off_target`, `manufacturing_failure`, `other`.

No outcome category is dropped during normalization. The full normalized table and a negative/failure subset are both written to `reports/v1.0/cycle1/`.
