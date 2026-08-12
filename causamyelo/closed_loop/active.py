from __future__ import annotations
import hashlib, json
import numpy as np
import pandas as pd


def select_experiments(pool:pd.DataFrame, mean_pred:np.ndarray, std_pred:np.ndarray, outcomes:list[str], n:int=12):
    score_idx=outcomes.index("spatial_therapeutic_score")
    # Acquisition mixes exploitation and epistemic disagreement; diversity bonus discourages selecting only one context.
    z=pool[["experiment_id","context_id","therapy_id"]].copy()
    z["predicted_spatial_score"]=mean_pred[:,score_idx]
    z["uncertainty"]=std_pred[:,score_idx]
    pred=(z.predicted_spatial_score-z.predicted_spatial_score.mean())/(z.predicted_spatial_score.std(ddof=0)+1e-9)
    unc=(z.uncertainty-z.uncertainty.mean())/(z.uncertainty.std(ddof=0)+1e-9)
    z["base_acquisition"]=pred+.70*unc
    selected=[]; used={}
    remaining=z.copy()
    while len(selected)<min(n,len(remaining)):
        bonus=remaining.context_id.map(lambda c: .30/(1+used.get(c,0)))
        idx=(remaining.base_acquisition+bonus).idxmax(); row=remaining.loc[idx].copy(); row["acquisition_score"]=float(row.base_acquisition+bonus.loc[idx]); selected.append(row); used[row.context_id]=used.get(row.context_id,0)+1; remaining=remaining.drop(index=idx)
    out=pd.DataFrame(selected).reset_index(drop=True)
    freeze_payload=out[["experiment_id","context_id","therapy_id","predicted_spatial_score","uncertainty","acquisition_score"]].to_dict(orient="records")
    freeze=hashlib.sha256(json.dumps(freeze_payload,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return out,freeze
