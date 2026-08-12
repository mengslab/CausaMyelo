from __future__ import annotations
from pathlib import Path
import json
import pandas as pd

REQUIRED_LIMS_COLUMNS=["experiment_id","context_id","therapy_id","status","model_freeze_sha256","acquisition_score"]

def export_lims_contract(selected:pd.DataFrame, freeze_sha256:str, path:str|Path):
    z=selected[["experiment_id","context_id","therapy_id","acquisition_score"]].copy(); z["status"]="planned"; z["model_freeze_sha256"]=freeze_sha256; z=z[REQUIRED_LIMS_COLUMNS]; Path(path).parent.mkdir(parents=True,exist_ok=True); z.to_csv(path,index=False); return z

def export_eln_manifest(selected:pd.DataFrame, freeze_sha256:str, path:str|Path):
    obj={"contract_version":"0.9.0","synthetic_demo":True,"model_freeze_sha256":freeze_sha256,"experiments":selected[["experiment_id","context_id","therapy_id","acquisition_score"]].to_dict(orient="records"),"truth_boundary":"Interchange contract only; no external LIMS/ELN connection is bundled."}; Path(path).write_text(json.dumps(obj,indent=2)); return obj

def ingest_lims_results(path:str|Path):
    df=pd.read_csv(path); missing=[c for c in ["experiment_id","context_id","therapy_id","status"] if c not in df.columns]
    if missing: raise ValueError(f"Missing LIMS result columns: {missing}")
    if not set(df.status).issubset({"completed","failed"}): raise ValueError("LIMS results status must be completed/failed")
    return df
