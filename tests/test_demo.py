import pandas as pd
from causamyelo.demo.generate_v030 import generate_demo, UNSEEN_INTERVENTION


def test_v030_demo_is_irregular_and_contains_holdout(tmp_path):
    m=generate_demo(tmp_path,n_donors=3,cells_per_sample=1,n_barcodes=8)
    t=pd.read_csv(tmp_path/"temporal_state.csv")
    d=t.sort_values(["donor_id","condition","time_h"]).groupby(["donor_id","condition"])["time_h"].diff().dropna()
    assert m["sampling"]=="irregular"
    assert d.nunique()>2
    assert UNSEEN_INTERVENTION in m["conditions"]
    assert (tmp_path/"lineage_barcodes.csv").exists()
