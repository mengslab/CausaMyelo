from pathlib import Path
import pandas as pd
import pytest
from causamyelo.cycle1.ingest import validate_longitudinal_gmp


def _write(path:Path, donors=4):
    rows=[]
    for d in range(donors):
        for t in [0,12,24]:
            rows.append({'donor_id':f'D{d}','sample_id':f'D{d}_{t}','time_h':t,'condition':'control',
                         'expansion_fold':1+0.08*t+0.03*d,'lineage_fidelity':0.9-0.002*t+0.003*d,
                         'xbp1s':0.5+0.01*t,'chop':0.2+0.002*t,'mitochondrial_state':0.7})
    pd.DataFrame(rows).to_csv(path,index=False)
    return path


def test_cycle1_real_longitudinal_contract(tmp_path):
    p=_write(tmp_path/'gmp.csv')
    df,meta=validate_longitudinal_gmp(p)
    assert len(meta['donors'])==4
    assert meta['longitudinal'] is True
    assert len(meta['sha256'])==64
    assert len(df)==12


def test_cycle1_requires_donor_aware_minimum(tmp_path):
    p=_write(tmp_path/'gmp.csv',donors=2)
    with pytest.raises(ValueError): validate_longitudinal_gmp(p)
