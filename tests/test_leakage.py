import pandas as pd
from causamyelo.validation.splits import donor_group_split
from causamyelo.validation.leakage import leakage_audit


def test_donor_group_split_has_no_overlap():
    m=pd.DataFrame({"cell_id":[f"c{i}" for i in range(8)],"sample_id":[f"s{i//2}" for i in range(8)],"donor_id":["d1"]*4+["d2"]*4})
    tr,te=donor_group_split(m,.5,17)
    assert leakage_audit(m,tr,te)["passed"]
