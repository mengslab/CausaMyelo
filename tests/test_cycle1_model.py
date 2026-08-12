from pathlib import Path
import pandas as pd
from causamyelo.cycle1.model import fit_temporal_model


def test_cycle1_model_freeze_and_donor_split(tmp_path):
    rows=[]
    for d in range(5):
        for t in [0,6,12,24]:
            rows.append({'donor_id':f'D{d}','sample_id':f'S{d}_{t}','time_h':t,'condition':'control',
                         'expansion_fold':1+0.1*t+0.04*d,'lineage_fidelity':0.94-0.003*t+0.002*d,
                         'xbp1s':0.4+0.02*t,'chop':0.12+0.002*t,'mitochondrial_state':0.7+0.001*t})
    df=pd.DataFrame(rows)
    fit=fit_temporal_model(df,tmp_path/'model.joblib')
    assert set(fit.train_donors).isdisjoint(fit.test_donors)
    assert set(fit.train_donors).isdisjoint(fit.calibration_donors)
    assert set(fit.test_donors).isdisjoint(fit.calibration_donors)
    assert 'donor_id' not in fit.feature_columns
    assert fit.artifact_path.exists()
    assert len(fit.artifact_sha256)==64
