import json
import pandas as pd
from causamyelo.cycle1.results import ingest_cycle1_results, calibrate_from_preregistered_predictions
from causamyelo.cycle1.experiment import freeze_experiment


def test_cycle1_negative_and_failure_results_are_retained(tmp_path):
    freeze_experiment(tmp_path,model_available=True)
    p=tmp_path/'results.csv'
    pd.DataFrame([
      {'experiment_id':'C1-BATCH-001','arm_id':'C1-CTRL','donor_id':'D1','outcome_status':'success','expansion_fold':1.2,'lineage_fidelity':0.9,'differentiated_function':0.5,'viability':0.9,'notes':''},
      {'experiment_id':'C1-BATCH-001','arm_id':'C1-MPO','donor_id':'D1','outcome_status':'no_effect','expansion_fold':1.2,'lineage_fidelity':0.9,'differentiated_function':0.5,'viability':0.9,'notes':'no benefit'},
      {'experiment_id':'C1-BATCH-001','arm_id':'C1-UPR','donor_id':'D2','outcome_status':'failed_assay','expansion_fold':None,'lineage_fidelity':None,'differentiated_function':None,'viability':None,'notes':'assay QC failure'},
    ]).to_csv(p,index=False)
    s=ingest_cycle1_results(tmp_path,p)
    assert s['n_results']==3
    assert s['n_negative_or_failed']==2
    neg=pd.read_csv(tmp_path/'reports/v1.0/cycle1/cycle1_negative_and_failed_results.csv')
    assert set(neg.outcome_status)=={'no_effect','failed_assay'}


def test_cycle1_does_not_invent_prospective_calibration(tmp_path):
    freeze_experiment(tmp_path,model_available=True)
    df=pd.DataFrame([{'experiment_id':'C1-BATCH-001','arm_id':'C1-MPO','donor_id':'D1','outcome_status':'success','expansion_fold':1.2}])
    r=calibrate_from_preregistered_predictions(tmp_path,df)
    assert r['passed'] is False
    assert r['available'] is False
