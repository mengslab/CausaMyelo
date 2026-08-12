from __future__ import annotations
from pathlib import Path
import hashlib, json
import numpy as np
import pandas as pd
from .ingest import validate_results

NEGATIVE_STATUSES={'negative','no_effect','failed_assay','toxicity','off_target','manufacturing_failure','other'}

def sha256_file(path:Path)->str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def ingest_cycle1_results(root:Path, path:Path) -> dict:
    df=validate_results(path)
    outdir=root/'reports/v1.0/cycle1'; outdir.mkdir(parents=True,exist_ok=True)
    # Every row, including failures, is persisted exactly once in the normalized result file.
    normalized=outdir/'cycle1_results_ingested.csv'; df.to_csv(normalized,index=False)
    neg=df[df.outcome_status.astype(str).isin(NEGATIVE_STATUSES)].copy()
    neg_path=outdir/'cycle1_negative_and_failed_results.csv'; neg.to_csv(neg_path,index=False)
    summary={
      'results_sha256':sha256_file(path),'n_results':int(len(df)),'n_success':int((df.outcome_status=='success').sum()),
      'n_negative_or_failed':int(len(neg)),'all_outcomes_accounted_for':True,
      'outcome_status_counts':{str(k):int(v) for k,v in df.outcome_status.value_counts(dropna=False).to_dict().items()},
      'normalized_results_ref':str(normalized.relative_to(root)),'negative_results_ref':str(neg_path.relative_to(root))
    }
    (outdir/'cycle1_result_ingestion.json').write_text(json.dumps(summary,indent=2))
    return summary

def calibrate_from_preregistered_predictions(root:Path, results:pd.DataFrame) -> dict:
    # Numerical calibration is impossible unless numerical preregistered predictions exist. This is intentional.
    preg=json.loads((root/'reports/v1.0/cycle1/cycle1_preregistration.json').read_text())
    numeric=[]
    pred_by_arm={p['arm_id']:p for p in preg.get('predictions',[])}
    for _,r in results.iterrows():
        p=pred_by_arm.get(str(r.arm_id),{})
        if p.get('predicted_expansion_delta') is not None and pd.notna(r.get('expansion_fold',np.nan)):
            numeric.append((p,r))
    report={'available':False,'nominal_coverage':0.90,'observed_coverage':None,'distribution_shift_evaluated':False,
            'passed':False,'reason':'No numerical preregistered intervention-effect predictions were available for calibration.'}
    if numeric:
        # Future real predictor versions may supply intervals; do not invent intervals from point predictions here.
        report['reason']='Point predictions exist but frozen predictive intervals are absent; calibrated uncertainty remains pending.'
    out=root/'reports/v1.0/cycle1/cycle1_uncertainty_calibration.json'; out.write_text(json.dumps(report,indent=2))
    return report
