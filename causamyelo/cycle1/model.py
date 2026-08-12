from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import hashlib, json
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.multioutput import MultiOutputRegressor
from sklearn.metrics import r2_score, mean_absolute_error
import joblib

TARGETS=['next_expansion_fold','next_lineage_fidelity']

@dataclass
class FitResult:
    artifact_path: Path
    artifact_sha256: str
    train_donors: list[str]
    calibration_donors: list[str]
    test_donors: list[str]
    feature_columns: list[str]
    metrics: dict
    calibration: dict
    temporal_pairs: pd.DataFrame
    model: object


def _sha(path: Path)->str:
    h=hashlib.sha256(path.read_bytes()).hexdigest()
    return h


def make_pairs(df: pd.DataFrame) -> pd.DataFrame:
    rows=[]
    for donor, g in df.sort_values(['donor_id','condition','time_h']).groupby(['donor_id','condition'], sort=False):
        g=g.sort_values('time_h').reset_index(drop=True)
        for i in range(len(g)-1):
            a,b=g.iloc[i],g.iloc[i+1]
            if float(b.time_h) <= float(a.time_h):
                continue
            r=a.to_dict()
            r['next_expansion_fold']=float(b.expansion_fold)
            r['next_lineage_fidelity']=float(b.lineage_fidelity)
            r['target_time_h']=float(b.time_h)
            r['delta_t_h']=float(b.time_h-a.time_h)
            rows.append(r)
    out=pd.DataFrame(rows)
    if out.empty:
        raise ValueError('No forward temporal pairs could be formed')
    return out


def _split_donors(donors:list[str]):
    donors=sorted(donors)
    n=len(donors)
    if n < 3:
        raise ValueError('Need at least 3 donors')
    test=[donors[-1]]
    calibration=[donors[-2]] if n>=4 else []
    train=[d for d in donors if d not in test+calibration]
    return train,calibration,test


def fit_temporal_model(df: pd.DataFrame, artifact_path: Path) -> FitResult:
    pairs=make_pairs(df)
    donors=sorted(pairs.donor_id.astype(str).unique().tolist())
    train_donors,cal_donors,test_donors=_split_donors(donors)
    excluded={'donor_id','sample_id','experiment_id','next_expansion_fold','next_lineage_fidelity','target_time_h'}
    candidate=[c for c in pairs.columns if c not in excluded]
    feature_columns=[]
    for c in candidate:
        if c in {'condition','source_type','cohort_id','lab_id'} or pd.api.types.is_numeric_dtype(pairs[c]):
            feature_columns.append(c)
    # Prevent direct donor identity leakage; current outcome is allowed because the task is future-state prediction.
    feature_columns=[c for c in feature_columns if c!='donor_id']
    cat=[c for c in feature_columns if not pd.api.types.is_numeric_dtype(pairs[c])]
    num=[c for c in feature_columns if c not in cat]
    prep=ColumnTransformer([
        ('num',Pipeline([('imp',SimpleImputer(strategy='median')),('scale',StandardScaler())]),num),
        ('cat',Pipeline([('imp',SimpleImputer(strategy='most_frequent')),('ohe',OneHotEncoder(handle_unknown='ignore'))]),cat),
    ])
    model=Pipeline([('prep',prep),('reg',MultiOutputRegressor(Ridge(alpha=2.0)))])
    tr=pairs[pairs.donor_id.astype(str).isin(train_donors)]
    te=pairs[pairs.donor_id.astype(str).isin(test_donors)]
    model.fit(tr[feature_columns], tr[TARGETS])
    pred=model.predict(te[feature_columns])
    metrics={}
    for j,t in enumerate(TARGETS):
        y=te[t].to_numpy()
        metrics[t]={
            'r2':float(r2_score(y,pred[:,j])) if len(y)>1 else float('nan'),
            'mae':float(mean_absolute_error(y,pred[:,j])),
            'n_test':int(len(y)),
        }
    # Split-conformal absolute residuals on calibration donors when available; otherwise mark not calibrated.
    calibration={'available':False,'nominal_coverage':0.90,'quantiles':{},'observed_coverage':{}}
    if cal_donors:
        ca=pairs[pairs.donor_id.astype(str).isin(cal_donors)]
        cp=model.predict(ca[feature_columns])
        q={}
        for j,t in enumerate(TARGETS):
            resid=np.abs(ca[t].to_numpy()-cp[:,j])
            q[t]=float(np.quantile(resid,0.90,method='higher')) if len(resid) else float('nan')
        calibration={'available':True,'nominal_coverage':0.90,'quantiles':q,'calibration_donors':cal_donors}
    artifact_path.parent.mkdir(parents=True,exist_ok=True)
    joblib.dump({'model':model,'features':feature_columns,'targets':TARGETS,'calibration':calibration},artifact_path)
    return FitResult(artifact_path,_sha(artifact_path),train_donors,cal_donors,test_donors,feature_columns,metrics,calibration,pairs,model)
