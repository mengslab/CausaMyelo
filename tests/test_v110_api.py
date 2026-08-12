from pathlib import Path
from fastapi.testclient import TestClient
from causamyelo.app_v110.api import app, ROOT

client=TestClient(app)

def test_health():
    r=client.get('/api/health'); assert r.status_code==200
    j=r.json(); assert j['release'] in ('1.1.0-beta','1.1.0-rc','1.1.0'); assert j['platform_validation_status']=='NOT_VALIDATED'

def test_default_project_and_dataset():
    ps=client.get('/api/projects').json(); assert any(p['project_id']=='gse150344-reference' for p in ps)
    ds=client.get('/api/datasets').json(); assert ds[0]['dataset_id']=='GSE150344'; assert ds[0]['data_class']=='REAL_PUBLIC_REFERENCE'; assert ds[0]['longitudinal'] is False

def test_gse_samples_and_truthfulness():
    d=client.get('/api/datasets/GSE150344').json(); labs={x['label'] for x in d['samples']}
    assert {'HSC','GMP','MEP','CMP','CLP','SCF/2i expanded bone marrow cell'} <= labs
    assert d['truthfulness']['longitudinal'] is False
    assert d['truthfulness']['prospective'] is False

def test_model_registry_has_reference_and_planned_baker_adapters():
    m=client.get('/api/models').json(); ids={x['model_id'] for x in m}
    assert 'GSE150344_GMP_STATE_REFERENCE' in ids
    assert {'PLACER','NA-MPNN','CA_RFDiffusion','RFdiffusion_All_Atom','RoseTTAFold_All_Atom'} <= ids

def test_react_shell_exists_and_is_offline_self_contained():
    import json
    assets=json.loads((ROOT/'frontend/dist/asset_manifest.json').read_text())
    txt=(ROOT/'frontend/dist'/assets['app_asset']).read_text(); html=(ROOT/'frontend/dist/index.html').read_text()
    assert 'ReactDOM.render' in txt
    assert '/static/'+assets['react_asset'] in html
    assert '/static/'+assets['react_dom_asset'] in html
    assert '/static/'+assets['app_asset'] in html
    assert 'cdnjs.cloudflare.com' not in html and 'unpkg.com' not in html
    assert (ROOT/'frontend/dist/vendor/react.production.min.js').stat().st_size > 5000
    assert (ROOT/'frontend/dist/vendor/react-dom.production.min.js').stat().st_size > 50000

def test_reference_build_requires_explicit_mapping_confirmation():
    r=client.post('/api/gmp/reference/materialize-build',json={'confirm_series_order_map':False})
    assert r.status_code==422
