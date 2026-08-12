# CausaMyelo v1.0 Experimental Cycle 1

## Purpose
Cycle 1 is the first real-evidence transition for CausaMyelo. It is deliberately not a new synthetic benchmark. The cycle state machine requires a genuine longitudinal GMP measurement matrix before model freeze, a model/experiment freeze before result ingestion, complete ingestion of successes and failures, and uncertainty evidence before the cycle can be marked complete.

## State machine
1. `AWAITING_REAL_GMP_DATA`
2. `MODEL_FROZEN_AWAITING_WETLAB`
3. `RESULTS_INGESTED_CALIBRATION_PENDING`
4. `CYCLE1_COMPLETED`

A public paper, repository landing page, synthetic demo, unexecuted protocol, or manually edited Boolean cannot advance the state machine.

## Supported command
```bash
sh run.sh
```

Optional real inputs:
```bash
sh run.sh --gmp-data /path/to/gmp_longitudinal.csv --results /path/to/cycle1_results.csv
```

For automation/CI that must fail unless Cycle 1 is complete:
```bash
sh run.sh --require-cycle1-complete
```

## Freeze order
`data SHA-256 -> donor split -> model artifact SHA-256 -> preregistration -> experiment/LIMS/ELN freeze -> wet-lab execution -> result ingestion -> uncertainty evaluation -> posterior/evidence update`.

## Truthfulness boundary
NCBI GEO **GSE150344** is registered as a verified real public GMP-state anchor. It contains single-cell profiles of HSC, GMP, MEP, CMP, CLP and SCF/2i-expanded cells, but it is not longitudinal. Therefore it can support real-state anchoring and future GMP-state validation, while the Cycle 1 temporal/metabolic model still requires a genuine longitudinal GMP measurement matrix. The package cannot execute laboratory work; until genuine prospective results are supplied, success/failure outcomes remain pending rather than simulated.
