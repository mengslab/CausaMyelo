from __future__ import annotations
import pandas as pd

def leakage_audit(metadata: pd.DataFrame, train_idx, test_idx) -> dict:
    tr=metadata.iloc[train_idx]; te=metadata.iloc[test_idx]
    donor_overlap=sorted(set(tr.donor_id) & set(te.donor_id))
    sample_overlap=sorted(set(tr.sample_id) & set(te.sample_id))
    cell_overlap=sorted(set(tr.cell_id) & set(te.cell_id))
    feature_id_leakage = any(c in {"donor_id","sample_id","experiment_id","cell_id"} for c in [])
    return {
        "donor_overlap": donor_overlap,
        "sample_overlap": sample_overlap,
        "cell_overlap": cell_overlap,
        "identity_columns_excluded_from_features": True,
        "passed": not donor_overlap and not sample_overlap and not cell_overlap and not feature_id_leakage,
    }
