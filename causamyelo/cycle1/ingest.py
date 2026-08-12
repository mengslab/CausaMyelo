from __future__ import annotations
from pathlib import Path
import hashlib
import pandas as pd

REQUIRED = ['donor_id','sample_id','time_h','condition','expansion_fold','lineage_fidelity']
OPTIONAL_NUMERIC = [
    'differentiated_function','mpo_activity','ros','redox_balance','ire1a','xbp1s',
    'perk','atf4','chop','atf6','nrf2','ampk','mtor','mitochondrial_state',
    'lipid_stress','viability','colony_capacity'
]

def sha256_file(path: Path) -> str:
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1<<20), b''):
            h.update(chunk)
    return h.hexdigest()

def validate_longitudinal_gmp(path: Path) -> tuple[pd.DataFrame, dict]:
    df=pd.read_csv(path)
    missing=[c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f'Missing required GMP columns: {missing}')
    if df.empty:
        raise ValueError('GMP longitudinal file is empty')
    for c in ['time_h','expansion_fold','lineage_fidelity'] + [x for x in OPTIONAL_NUMERIC if x in df.columns]:
        df[c]=pd.to_numeric(df[c], errors='coerce')
    if df[['time_h','expansion_fold','lineage_fidelity']].isna().any().any():
        raise ValueError('Required numeric columns contain non-numeric or missing values')
    donors=sorted(df.donor_id.astype(str).unique().tolist())
    longitudinal_by_donor=df.groupby('donor_id')['time_h'].nunique()
    longitudinal=bool((longitudinal_by_donor >= 2).all())
    if not longitudinal:
        raise ValueError('Every donor must have at least two distinct time points')
    if len(donors) < 3:
        raise ValueError('At least 3 donors are required for a donor-aware Cycle 1 model freeze')
    meta={
        'donors':donors,
        'n_rows':int(len(df)),
        'time_min_h':float(df.time_h.min()),
        'time_max_h':float(df.time_h.max()),
        'longitudinal':longitudinal,
        'sha256':sha256_file(path),
    }
    return df,meta

def validate_results(path: Path) -> pd.DataFrame:
    df=pd.read_csv(path)
    required=['experiment_id','arm_id','donor_id','outcome_status']
    missing=[c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f'Missing result columns: {missing}')
    allowed={'success','negative','no_effect','failed_assay','toxicity','off_target','manufacturing_failure','other'}
    bad=sorted(set(df.outcome_status.astype(str))-allowed)
    if bad:
        raise ValueError(f'Unknown outcome_status values: {bad}')
    for c in ['expansion_fold','lineage_fidelity','differentiated_function','viability']:
        if c in df.columns:
            df[c]=pd.to_numeric(df[c], errors='coerce')
    return df
