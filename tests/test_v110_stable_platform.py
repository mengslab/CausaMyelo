from pathlib import Path
import json
from fastapi.testclient import TestClient
from causamyelo.app_v110.api import app, ROOT
from causamyelo.app_v110.platform import releases, datasets

client=TestClient(app)

def test_stable_health_and_dashboard():
    h=client.get('/api/health').json(); assert h['release']=='1.1.0' and h['application_framework_status']=='STABLE'
    d=client.get('/api/platform/dashboard').json(); assert d['release_modules_total']>=15 and d['historical_synthetic_modules_passed']==9

def test_all_historical_release_reports_integrated():
    rs=releases(ROOT); versions={r['version'] for r in rs}
    for v in ['0.1.0','0.2.0','0.3.0','0.4.0','0.5.0','0.6.0','0.7.0','0.8.0','0.9.0','1.0.0','1.0.0-ref','1.1.0-alpha','1.1.0-beta','1.1.0-rc','1.1.0']:
        assert v in versions
    assert all(r['passed'] for r in rs if r['version'].startswith('0.'))

def test_dataset_classes_are_separate():
    ds=datasets(ROOT); classes={d['data_class'] for d in ds}
    assert 'REAL_PUBLIC_REFERENCE' in classes and any(x.startswith('SYNTHETIC') for x in classes) and 'REAL_DATA_REQUIRED' in classes
    g=[d for d in ds if d['dataset_id']=='GSE150344'][0]; assert g['longitudinal'] is False and g['prospective'] is False

def test_backend_smoke_report_truthful():
    p=ROOT/'reports/v1.1/stable/backend_smoke_tests.json'; assert p.exists(); d=json.loads(p.read_text())
    assert d['harness_passed'] is True and d['full_inference_executed'] is False
    assert d['backends']['na_mpnn']['status']=='ENTRYPOINT_SMOKE_PASS'
    assert d['backends']['placer']['status'] in {'ENTRYPOINT_REACHED_ENVIRONMENT_BLOCKED','ENTRYPOINT_SMOKE_PASS'}

def test_deployment_profiles_and_docs():
    for p in ['Dockerfile','docker-compose.yml','docker/README.md','slurm/genai_job.template.sbatch','slurm/ui_server.template.sbatch','.github/workflows/ci.yml','CONTRIBUTING.md','SECURITY.md','THIRD_PARTY_NOTICES.md','LICENSE']:
        assert (ROOT/p).exists(),p
    assert len(list((ROOT/'docs/v1.1/tutorials').glob('*.md')))>=5

def test_publication_stable_figures():
    f=ROOT/'reports/v1.1/stable/figures/figure_manifest.json'; assert f.exists(); d=json.loads(f.read_text())
    assert d['publication_grade'] and d['png_dpi']==600 and len(d['files'])>=12

def test_stable_frontend_contains_platform_workspaces():
    m=json.loads((ROOT/'frontend/dist/asset_manifest.json').read_text()); js=(ROOT/'frontend/dist'/m['app_asset']).read_text()
    for x in ['Production Dashboard','Platform Atlas','Validation & Evidence','Design Studio','Baker GenAI Studio','Publication Studio']:
        assert x in js

def test_no_baker_source_or_checkpoint_redistribution():
    forbidden=['NA-MPNN-main','PLACER-main','CA_RFDiffusion-main','rf_diffusion_all_atom-main','RoseTTAFold-All-Atom-main']
    paths=[p.as_posix() for p in ROOT.rglob('*') if p.is_file()]
    assert not any(any(f in x for f in forbidden) for x in paths)
