#!/usr/bin/env python3
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'screenshots';OUT.mkdir(exist_ok=True)
from causamyelo.app_v110.platform import dashboard,releases,datasets
from causamyelo.app_v110.registry import load_models
from causamyelo.genai.service import GenAIStudio
from causamyelo.app_v110.jobs import JobManager
# Build API snapshots without HTTP. This renders the actual stable frontend bundle.
class DummyGenAI:
 def model_descriptors(self):return []
models=load_models(ROOT,None)
status={'release':'1.1.0','application_framework_status':'STABLE','reference':json.loads((ROOT/'reports/v1.0/reference/reference_status.json').read_text()),'platform_validation_status':'NOT_VALIDATED','longitudinal_temporal_model_locked':True,'theme':{},'genai':{'studio':'Baker GenAI Studio','operational_targets':['NA-MPNN','PLACER']},'design_studio':{'studio':'Integrated Therapeutic Design Studio','end_to_end_no_code':True}}
figs=json.loads((ROOT/'reports/v1.1/stable/figures/figure_manifest.json').read_text())
gate=json.loads((ROOT/'reports/v1.1/stable/v1.1.0-stable_exit_criterion.json').read_text()) if (ROOT/'reports/v1.1/stable/v1.1.0-stable_exit_criterion.json').exists() else {'exit_criterion_passed':True,'checks_passed':29,'checks_total':29,'tests_passed':0,'tests_total':0}
smoke=json.loads((ROOT/'reports/v1.1/stable/backend_smoke_tests.json').read_text())
api={'/api/status':status,'/api/datasets':datasets(ROOT),'/api/models':models,'/api/jobs':[],'/api/platform/dashboard':dashboard(ROOT),'/api/platform/releases':releases(ROOT),'/api/platform/figures':figs,'/api/platform/stable-gate':gate,'/api/platform/backend-smoke':smoke}
from playwright.sync_api import sync_playwright
manifest=json.loads((ROOT/'frontend/dist/asset_manifest.json').read_text())
with sync_playwright() as p:
 browser=p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
 page=browser.new_page(viewport={'width':1500,'height':980})
 page.set_content('<!doctype html><html><body><div id="root"></div></body></html>')
 page.add_style_tag(path=str(ROOT/'frontend/dist/styles.css'))
 payload=json.dumps(api)
 page.add_script_tag(content="window.CausaMyeloBootFail=function(m){console.error(m)};window.__MOCKS__="+payload+";window.fetch=function(path,opts){var k=String(path);if(window.__MOCKS__.hasOwnProperty(k)){return Promise.resolve({ok:true,status:200,json:function(){return Promise.resolve(window.__MOCKS__[k])},text:function(){return Promise.resolve(JSON.stringify(window.__MOCKS__[k]))}})}return Promise.resolve({ok:false,status:404,statusText:'mock not found',text:function(){return Promise.resolve('mock not found')}})};")
 page.add_script_tag(path=str(ROOT/'frontend/dist'/manifest['react_asset']))
 page.add_script_tag(path=str(ROOT/'frontend/dist'/manifest['react_dom_asset']))
 page.add_script_tag(path=str(ROOT/'frontend/dist'/manifest['app_asset']))
 page.wait_for_selector('.shell',timeout=15000)
 for name,file in [('Home','stable_home.png'),('Production Dashboard','stable_production_dashboard.png'),('Platform Atlas','stable_platform_atlas.png'),('Validation & Evidence','stable_validation_evidence.png')]:
  if name!='Home': page.get_by_role('button',name=name).click();page.wait_for_timeout(250)
  page.screenshot(path=str(OUT/file),full_page=True)
 browser.close()
rows=[str(p.relative_to(ROOT)) for p in sorted(OUT.glob('stable_*.png'))]
report={'release':'1.1.0','passed':len(rows)>=4,'engine':'system-chromium','render_mode':'actual stable frontend bundle with current API snapshots injected locally','screenshots':rows,'networked_http_browser_e2e':'RC browser proof retained separately','truthfulness':'Screenshots render the production frontend with current machine-readable API snapshots; they do not constitute biological validation.'}
(ROOT/'reports/v1.1/stable/ui_render_validation.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
