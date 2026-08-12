import pandas as pd
from causamyelo.virtual_gmp.donor import DonorLatentEncoder


def test_donor_encoder_does_not_require_seen_donor_identity():
    rows=[]
    for i,d in enumerate(["d1","d2","d3","d4"]):
        for t in [0,3,6]: rows.append({"donor_id":d,"condition":"control","time_h":t,"a":i+.1*t,"b":2*i-.05*t})
    x=pd.DataFrame(rows)
    enc=DonorLatentEncoder(n_components=2,baseline_h=6).fit(x,["d1","d2","d3"],["a","b"])
    z=enc.transform(x,["d4"])
    assert z.iloc[0].donor_id=="d4"
    assert {"donor_z0"}.issubset(z.columns)
