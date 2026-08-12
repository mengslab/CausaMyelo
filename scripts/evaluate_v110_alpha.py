#!/usr/bin/env python3
from __future__ import annotations
from pathlib import Path
import json, time
from PIL import Image
from fastapi.testclient import TestClient
from causamyelo.app_v110.api import app, ROOT, PROJECTS, JOBS, EXPORTS
from causamyelo.app_v110.publication import export_gse150344_reference_figure


def check(name, ok, detail=None): return {'criterion':name,'passed':bool(ok),'detail':detail}

def main():
    checks=[]
    index=ROOT/'frontend/dist/index.html'; css=ROOT/'frontend/dist/styles.css'; asset_manifest=ROOT/'frontend/dist/asset_manifest.json'
    assets=json.loads(asset_manifest.read_text()); js=ROOT/'frontend/dist'/assets['app_asset']; vendor_react=ROOT/'frontend/dist'/assets['react_asset']; vendor_dom=ROOT/'frontend/dist'/assets['react_dom_asset']
    html=index.read_text(); appjs=js.read_text()
    checks.append(check('react_fastapi_shell',index.exists() and js.exists() and css.exists() and 'ReactDOM.render' in appjs,str(index)))
    checks.append(check('offline_react_runtime',vendor_react.exists() and vendor_react.stat().st_size>5000 and vendor_dom.exists() and vendor_dom.stat().st_size>50000 and ('/static/'+assets['react_asset']) in html and ('/static/'+assets['react_dom_asset']) in html,{'react_bytes':vendor_react.stat().st_size if vendor_react.exists() else 0,'react_dom_bytes':vendor_dom.stat().st_size if vendor_dom.exists() else 0}))
    checks.append(check('fingerprinted_frontend_assets','app-alpha3-' in assets['app_asset'] and assets['app_asset'] in html and assets['react_asset'] in html and assets['react_dom_asset'] in html,assets))
    checks.append(check('no_external_frontend_runtime','cdnjs.cloudflare.com' not in html and 'unpkg.com' not in html and 'https://cdn' not in html,'runtime works offline / behind institutional firewalls'))
    checks.append(check('staged_boot_diagnostic','CausaMyeloBootFail' in html and '__CAUSAMYELO_APP_BUNDLE_EXECUTED__' in html and '__CAUSAMYELO_REACT_RENDERED__' in html,'boot diagnostics report load/execute/render stages'))
    client=TestClient(app)
    h=client.get('/api/health'); checks.append(check('fastapi_health',h.status_code==200 and h.json().get('ok') is True and h.json().get('frontend_build')=='1.1.0-alpha.3',h.json()))
    diag=client.get('/api/frontend-diagnostics'); checks.append(check('frontend_asset_diagnostics',diag.status_code==200 and diag.json().get('build')=='1.1.0-alpha.3' and all(v.get('exists') for v in diag.json().get('assets',{}).values()),diag.json()))
    shell=client.get('/'); checks.append(check('frontend_no_store_cache_policy','no-store' in shell.headers.get('cache-control',''),'prevents stale Safari shell/application reuse'))
    st=client.get('/api/status').json(); checks.append(check('biological_validation_boundary',st.get('platform_validation_status')=='NOT_VALIDATED' and st.get('longitudinal_temporal_model_locked') is True,st.get('platform_validation_status')))
    ps=client.get('/api/projects').json(); checks.append(check('project_system',any(x.get('project_id')=='gse150344-reference' for x in ps),len(ps)))
    ds=client.get('/api/datasets').json(); g=client.get('/api/datasets/GSE150344').json()
    checks.append(check('gse150344_real_dataset_registered',len(ds)==1 and ds[0].get('data_class')=='REAL_PUBLIC_REFERENCE' and g.get('truthfulness',{}).get('longitudinal') is False,ds[0] if ds else None))
    samples=g.get('samples',[]); labs={x.get('label') for x in samples}
    checks.append(check('gse150344_reference_roles',{'HSC','GMP','MEP','CMP','CLP','SCF/2i expanded bone marrow cell'}.issubset(labs),sorted(labs)))
    models=client.get('/api/models').json(); checks.append(check('model_registry',len(models)>=6 and any(x.get('model_id')=='GSE150344_GMP_STATE_REFERENCE' for x in models),len(models)))
    checks.append(check('job_interface',client.get('/api/jobs').status_code==200,'file-backed queue API'))
    # Export directly for deterministic release-gate validation; UI invokes the same function through the job API.
    result=export_gse150344_reference_figure(ROOT,EXPORTS,'gse150344-reference','publication')
    b=Path(result['bundle_path'])
    required=['GSE150344_GMP_state_reference.svg','GSE150344_GMP_state_reference.pdf','GSE150344_GMP_state_reference_600dpi.png','source_data.csv','figure_spec.json','caption.txt','provenance.json','manifest.json']
    checks.append(check('publication_bundle_complete',all((b/x).exists() and (b/x).stat().st_size>0 for x in required),required))
    try:
        im=Image.open(b/'GSE150344_GMP_state_reference_600dpi.png'); dpi=im.info.get('dpi',(0,0)); dims=im.size
        highres=dims[0]>=3500 and dims[1]>=4000
    except Exception as e: dpi=(0,0);dims=(0,0);highres=False
    checks.append(check('publication_high_resolution',highres,{'pixels':dims,'dpi_metadata':dpi}))
    spec=json.loads((b/'figure_spec.json').read_text()); prov=json.loads((b/'provenance.json').read_text())
    checks.append(check('figure_source_and_provenance',spec.get('synthetic_embedding_used') is False and prov.get('accession')=='GSE150344' and prov.get('platform_validation_status')=='NOT_VALIDATED',{'synthetic_embedding_used':spec.get('synthetic_embedding_used')}))
    # Verify the UI can submit the same export without Python/CLI.
    j=client.post('/api/publication/export',json={'project_id':'gse150344-reference','preset':'publication'}).json(); jid=j['job_id']
    final=None
    for _ in range(120):
        final=client.get('/api/jobs/'+jid).json()
        if final.get('status') in ('COMPLETED','FAILED'):break
        time.sleep(.05)
    checks.append(check('non_programmer_export_workflow',final and final.get('status')=='COMPLETED',final.get('status') if final else None))
    checks.append(check('central_visualization_theme',(ROOT/'causamyelo/app_v110/theme.py').exists() and '--real:#2f6f9f' in css.read_text(),'balanced semantic UI + publication theme'))
    checks.append(check('default_ui_runner','scripts/run_app.py' in (ROOT/'run.sh').read_text() and 'HEADLESS=0' in (ROOT/'run.sh').read_text(),'sh run.sh defaults to UI'))
    passed=all(x['passed'] for x in checks)
    report={'release':'1.1.0-alpha.3','component':'CausaMyelo UX','exit_criterion':'A non-programmer can use GSE150344 and export a publication-grade GMP-state figure without touching Python.',
            'checks':checks,'passed_count':sum(x['passed'] for x in checks),'total_checks':len(checks),'exit_criterion_passed':passed,
            'application_framework_status':'ALPHA_VALIDATED' if passed else 'ALPHA_GATE_FAILED','biological_platform_status':'NOT_VALIDATED',
            'truthfulness':'The alpha application gate validates UX/software workflow, not therapeutic or prospective biological validation.'}
    out=ROOT/'reports/v1.1/v1.1.0-alpha_exit_criterion.json'; out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps(report,indent=2,sort_keys=True))
    print(json.dumps(report,indent=2))
    raise SystemExit(0 if passed else 2)
if __name__=='__main__':main()
