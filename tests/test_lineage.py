import pandas as pd
from causamyelo.virtual_gmp.lineage import build_lineage_features


def test_lineage_features_preserve_diversity_signal():
    b=pd.DataFrame({
        "sample_id":["s1"]*3+["s2"]*3,"donor_id":["d1"]*6,"condition":["c"]*6,"time_h":[0]*3+[3]*3,
        "barcode_id":["a","b","c"]*2,"clone_fraction":[1/3,1/3,1/3,.8,.1,.1],
        "mono_probability":[.5]*6,"gran_probability":[.5]*6,
    })
    x=build_lineage_features(b).sort_values("time_h")
    assert x.iloc[0].clone_entropy>x.iloc[1].clone_entropy
    assert x.iloc[1].top_clone_fraction>x.iloc[0].top_clone_fraction
    assert "delta1__clone_entropy" in x.columns
