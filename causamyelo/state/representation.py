from __future__ import annotations
import numpy as np
import pandas as pd

STATE_DEFINITIONS = {
    "progenitor": ["rna__KIT", "rna__GATA2", "protein__CD34"],
    "cycling": ["rna__MKI67", "protein__KI67"],
    "upr_adaptive": ["rna__XBP1", "rna__HSPA5", "protein__XBP1s"],
    "upr_terminal": ["rna__DDIT3", "rna__ATF4", "protein__CHOP"],
    "oxidative_pressure": ["rna__MPO", "rna__CYBB", "functional__ROS"],
    "mitochondrial_reserve": ["rna__PPARGC1A", "metabolomics__ATP", "functional__OCR_reserve"],
    "lipid_stress": ["rna__PLIN2", "lipidomics__TG_index", "metabolomics__lactate"],
    "mono_priming": ["rna__CSF1R", "rna__LST1", "protein__CD64"],
    "gran_priming": ["rna__ELANE", "rna__GFI1", "protein__CD66b"],
    "chromatin_competence": ["atac__KIT_enh", "atac__XBP1_enh", "atac__OPEN_QUIESCENCE"],
    "differentiation_accessibility": ["atac__CSF1R_enh", "atac__ELANE_enh", "atac__OPEN_DIFFERENTIATION"],
}

def _z(x: pd.Series) -> pd.Series:
    s = x.astype(float)
    sd = s.std(ddof=0)
    return (s - s.mean()) / (sd if sd > 1e-12 else 1.0)

def build_state_representation(df: pd.DataFrame) -> pd.DataFrame:
    out = df[[c for c in ["cell_id", "donor_id", "sample_id", "experiment_id", "source_type", "time_h", "state_label"] if c in df.columns]].copy()
    for score, cols in STATE_DEFINITIONS.items():
        present = [c for c in cols if c in df.columns]
        if not present:
            out[score] = np.nan
        else:
            zcols = pd.concat([_z(df[c]) for c in present], axis=1)
            out[score] = zcols.mean(axis=1)
    out["resilience_index"] = (
        out["progenitor"].fillna(0) + out["upr_adaptive"].fillna(0) + out["mitochondrial_reserve"].fillna(0)
        - out["upr_terminal"].fillna(0) - out["oxidative_pressure"].fillna(0) - out["lipid_stress"].fillna(0)
    ) / 6.0
    return out
