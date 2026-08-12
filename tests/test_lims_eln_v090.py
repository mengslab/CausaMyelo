import pandas as pd
from causamyelo.closed_loop.lims_eln import export_lims_contract, export_eln_manifest, ingest_lims_results

def test_lims_eln_roundtrip(tmp_path):
    s=pd.DataFrame([{'experiment_id':'E1','context_id':'C1','therapy_id':'T1','acquisition_score':1.2}])
    z=export_lims_contract(s,'abc',tmp_path/'contract.csv'); m=export_eln_manifest(s,'abc',tmp_path/'eln.json')
    assert z.status.iloc[0]=='planned' and m['model_freeze_sha256']=='abc'
    r=pd.DataFrame([{'experiment_id':'E1','context_id':'C1','therapy_id':'T1','status':'completed'}]); r.to_csv(tmp_path/'results.csv',index=False)
    assert len(ingest_lims_results(tmp_path/'results.csv'))==1
