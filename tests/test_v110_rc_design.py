from pathlib import Path
import json
from fastapi.testclient import TestClient
from PIL import Image
from causamyelo.app_v110.api import app, ROOT
from causamyelo.schemas.candidate import TherapeuticCandidate

client=TestClient(app)

def complete_session():
    s=client.post('/api/design/sessions',json={'project_id':'gse150344-reference','name':'pytest rc session'}).json(); sid=s['session_id']
    ctx=client.get('/api/design/context').json(); car=ctx['car_fc_candidates'][0]['car_fc_id']
    s=client.post(f'/api/design/sessions/{sid}/configure',json={'car_fc_id':car,'objective_weights':{'antigen_routing_score':1.3}}).json()
    s=client.post(f'/api/design/sessions/{sid}/evaluate').json()
    s=client.post(f'/api/design/sessions/{sid}/freeze').json()
    return sid,s

def test_rc_health_and_context():
    h=client.get('/api/health').json(); assert h['release'] in ('1.1.0-rc','1.1.0'); assert h['studio'] in ('Integrated Therapeutic Design Studio','GitHub Research Platform'); assert h['platform_validation_status']=='NOT_VALIDATED'
    c=client.get('/api/design/context').json(); assert c['dataset']['dataset_id']=='GSE150344'; assert c['dataset']['data_class']=='REAL_PUBLIC_REFERENCE'; assert c['dataset']['longitudinal'] is False; assert len(c['therapeutic_candidates'])>=5

def test_complete_session_to_schema_validated_freeze():
    sid,s=complete_session(); assert s['stage']=='CANDIDATE_FROZEN'; assert s['candidate_freeze_sha256']
    p=ROOT/s['frozen_candidate_ref']; obj=json.loads(p.read_text()); v=TherapeuticCandidate.model_validate(obj); assert v.integrated_design.session_id==sid; assert v.integrated_design.dataset_id=='GSE150344'; assert v.validation_status.status=='NOT_VALIDATED'
    exp=json.loads((ROOT/s['experiment_freeze_ref']).read_text()); assert exp['wetlab_executed'] is False; assert exp['prospective_validation'] is False; assert exp['experiment_status']=='COMPUTATIONAL_CANDIDATE_FREEZE_ONLY'; assert exp['candidate_sha256']==s['candidate_freeze_sha256']

def test_pareto_and_candidate_comparison_present():
    sid,s=complete_session(); ev=s['evaluation']; assert ev['candidate_count']>=5; assert ev['pareto_count']>=1; assert ev['candidates'][0]['rank']==1; assert all('whole_cell_reward' in x and 'structure_score' in x for x in ev['candidates'])

def test_rc_figure_gallery_and_report():
    sid,s=complete_session(); g=client.post(f'/api/design/sessions/{sid}/figures').json(); assert g['figure_count']==5
    bundle=ROOT/g['bundle_ref']; pngs=list(bundle.glob('*_600dpi.png')); assert len(pngs)==5
    for p in pngs:
        im=Image.open(p); dpi=im.info.get('dpi',(0,0)); assert min(dpi)>=590
    r=client.post(f'/api/design/sessions/{sid}/report').json(); assert (ROOT/r['report_ref']).exists(); assert (ROOT/r['html_ref']).exists(); assert (ROOT/r['pdf_ref']).exists()

def test_evidence_provenance_and_performance():
    sid,s=complete_session(); ev=client.get(f'/api/design/sessions/{sid}/evidence').json(); assert any(x.get('event')=='CANDIDATE_FROZEN' for x in ev)
    pr=client.get(f'/api/design/sessions/{sid}/provenance').json(); assert pr['session_id']==sid; assert pr['source_catalogs']['gmp_reference']=='GSE150344'
    pf=client.get('/api/design/performance').json(); assert 'catalog_cache' in pf; assert pf['claim'].startswith('Performance diagnostics')

def test_frontend_has_no_code_design_and_gallery():
    m=json.loads((ROOT/'frontend/dist/asset_manifest.json').read_text()); js=(ROOT/'frontend/dist'/m['app_asset']).read_text(); assert 'Integrated Therapeutic Design Studio' in js; assert 'Run complete no-code session' in js; assert 'Pareto design workspace' in js; assert 'Figure gallery' in js; assert 'Evidence viewer' in js; assert '/api/design/sessions' in js
