from __future__ import annotations
import pandas as pd


def resilience_windows(df:pd.DataFrame,resilience_threshold:float=0.43,lineage_threshold:float=0.68,terminal_upr_max:float=0.46)->pd.DataFrame:
    """Identify contiguous irregular-time intervals satisfying the GMP expansion-resilience definition."""
    rows=[]
    keys=["donor_id","condition"]
    for (donor,condition),g in df.sort_values(keys+["time_h"]).groupby(keys,sort=False):
        ok=(g["resilience_index"]>=resilience_threshold)&(g["lineage_fidelity"]>=lineage_threshold)&(g["terminal_upr"]<=terminal_upr_max)
        active=None; prev_t=None; total=0.0; intervals=[]
        for t,flag in zip(g["time_h"].astype(float),ok):
            if flag and active is None: active=float(t)
            if prev_t is not None and flag: total += max(0.0,float(t)-float(prev_t))
            if (not flag) and active is not None:
                intervals.append((active,float(prev_t))); active=None
            prev_t=float(t)
        if active is not None and prev_t is not None: intervals.append((active,float(prev_t)))
        rows.append({"donor_id":donor,"condition":condition,"resilience_hours":float(total),"n_windows":len(intervals),"windows":";".join([f"{a:.2f}-{b:.2f}" for a,b in intervals]),"fraction_observations_resilient":float(ok.mean())})
    return pd.DataFrame(rows)
