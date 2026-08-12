from __future__ import annotations
import numpy as np
import pandas as pd

def donor_group_split(metadata: pd.DataFrame, test_fraction=0.25, seed=17):
    donors = np.array(sorted(metadata["donor_id"].unique()))
    rng = np.random.default_rng(seed)
    rng.shuffle(donors)
    n_test = max(1, int(round(len(donors) * test_fraction)))
    test_donors = set(donors[:n_test])
    test_mask = metadata["donor_id"].isin(test_donors)
    return np.where(~test_mask)[0], np.where(test_mask)[0]
