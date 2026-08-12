from __future__ import annotations
import numpy as np
import pandas as pd


def build_lineage_features(barcodes: pd.DataFrame) -> pd.DataFrame:
    """Aggregate raw lineage-barcode fractions into causal sample-level history features."""
    required={"sample_id","donor_id","condition","time_h","barcode_id","clone_fraction"}
    missing=required-set(barcodes.columns)
    if missing: raise ValueError(f"Missing lineage columns: {sorted(missing)}")
    rows=[]
    for keys,g in barcodes.groupby(["sample_id","donor_id","condition","time_h"],sort=False):
        p=np.asarray(g["clone_fraction"],dtype=float); p=np.maximum(p,1e-12); p=p/p.sum()
        h=float(-(p*np.log(p)).sum())
        rows.append({
            "sample_id":keys[0],"donor_id":keys[1],"condition":keys[2],"time_h":float(keys[3]),
            "clone_entropy":float(h/np.log(len(p))),
            "effective_clone_count":float(np.exp(h)),
            "top_clone_fraction":float(p.max()),
            "lineage_mono_bias":float(np.sum(p*np.asarray(g.get("mono_probability",0.5),dtype=float))),
            "lineage_gran_bias":float(np.sum(p*np.asarray(g.get("gran_probability",0.5),dtype=float))),
        })
    out=pd.DataFrame(rows).sort_values(["donor_id","condition","time_h"]).reset_index(drop=True)
    grp=out.groupby(["donor_id","condition"],sort=False)
    for c in ["clone_entropy","effective_clone_count","top_clone_fraction","lineage_mono_bias","lineage_gran_bias"]:
        out[f"lag1__{c}"]=grp[c].shift(1)
        out[f"delta1__{c}"]=out[c]-out[f"lag1__{c}"]
    return out
