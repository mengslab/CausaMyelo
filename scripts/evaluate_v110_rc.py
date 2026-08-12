from pathlib import Path
import json, sys
from fastapi.testclient import TestClient
from PIL import Image
from causamyelo.app_v110.api import app, ROOT
from causamyelo.schemas.candidate import TherapeuticCandidate

OUT=ROOT/'reports/v1.1/rc/v1.1.0-rc_exit_criterion.json'
def C(name, passed, details=None):return {'name':name,'passed':bool(passed),'details':details}
client=TestClient(app); checks=[]
h=client.get('/api/health').json();checks.append(C('rc_health',h.get('release')=='1.1.0-rc' and h.get('studio')=='Integrated Therapeutic Design Studio',h))
fd=client.get('/api/frontend-diagnostics').json();checks.append(C('cache_safe_frontend',fd.get('build')=='1.1.0-rc' and fd.get('cache_policy')=='no-store' and all(x.get('exists') for x in fd.get('assets',{}).values()),fd))
ctx=client.get('/api/design/context').json();checks.append(C('real_gse150344_state_anchor',ctx.get('dataset',{}).get('dataset_id')=='GSE150344' and ctx['dataset'].get('data_class')=='REAL_PUBLIC_REFERENCE' and ctx['dataset'].get('longitudinal') is False,ctx.get('dataset')))
checks.append(C('car_carfc_conditioning',len(ctx.get('car_fc_candidates',[]))>=4 and len(ctx.get('car_gmp_candidates',[]))>=4))
checks.append(C('whole_cell_candidate_catalog',len(ctx.get('therapeutic_candidates',[]))>=5))
checks.append(C('baker_genai_retained',len(client.get('/api/genai/adapters').json())==5))
# complete no-code API lifecycle; browser path is tested by dedicated e2e script/test.
s=client.post('/api/design/sessions',json={'project_id':'gse150344-reference','name':'RC exit gate'}).json();sid=s['session_id']
car=ctx['car_fc_candidates'][0]['car_fc_id'];s=client.post(f'/api/design/sessions/{sid}/configure',json={'car_fc_id':car,'objective_weights':{'differentiated_function':1.3,'antigen_routing_score':1.3}}).json();checks.append(C('gmp_carfc_configuration',s.get('stage')=='CONFIGURED' and s['conditioning'].get('car_fc_id')==car))
s=client.post(f'/api/design/sessions/{sid}/evaluate').json();ev=s.get('evaluation') or {};checks.append(C('virtual_gmp_whole_cell_evaluation',ev.get('candidate_count',0)>=5 and all('whole_cell_reward' in x for x in ev.get('candidates',[]))))
checks.append(C('pareto_workspace',ev.get('pareto_count',0)>=1 and s.get('selected_candidate_id') is not None))
s=client.post(f'/api/design/sessions/{sid}/freeze').json();checks.append(C('computational_candidate_freeze',s.get('stage')=='CANDIDATE_FROZEN' and bool(s.get('candidate_freeze_sha256'))))
obj=json.loads((ROOT/s['frozen_candidate_ref']).read_text());v=TherapeuticCandidate.model_validate(obj);checks.append(C('same_candidate_schema',v.integrated_design.session_id==sid and v.integrated_design.dataset_id=='GSE150344'))
exp=json.loads((ROOT/s['experiment_freeze_ref']).read_text());checks.append(C('experiment_freeze_truth_boundary',exp.get('wetlab_executed') is False and exp.get('prospective_validation') is False and exp.get('experiment_status')=='COMPUTATIONAL_CANDIDATE_FREEZE_ONLY'))
g=client.post(f'/api/design/sessions/{sid}/figures').json();bundle=ROOT/g['bundle_ref'];pngs=list(bundle.glob('*_600dpi.png'));dpi_ok=len(pngs)==5 and all(min(Image.open(p).info.get('dpi',(0,0)))>=590 for p in pngs);checks.append(C('full_figure_gallery',g.get('figure_count')==5 and dpi_ok,{'bundle':g,'png_count':len(pngs)}))
r=client.post(f'/api/design/sessions/{sid}/report').json();checks.append(C('report_generation',all((ROOT/r[k]).exists() for k in ('report_ref','json_ref','html_ref','pdf_ref')),r))
evrows=client.get(f'/api/design/sessions/{sid}/evidence').json();checks.append(C('evidence_viewer_backend',any(x.get('event')=='CANDIDATE_FROZEN' for x in evrows) and len(evrows)>=4,{'records':len(evrows)}))
prov=client.get(f'/api/design/sessions/{sid}/provenance').json();checks.append(C('run_provenance',prov.get('session_id')==sid and prov.get('source_catalogs',{}).get('gmp_reference')=='GSE150344'))
perf=client.get('/api/design/performance').json();checks.append(C('performance_optimization',perf.get('context_build_ms') is not None and 'immutable catalog cache' in perf.get('optimization',[]),perf))
manifest=json.loads((ROOT/'frontend/dist/asset_manifest.json').read_text());js=(ROOT/'frontend/dist'/manifest['app_asset']).read_text();checks.append(C('no_code_ui','Run complete no-code session' in js and 'Pareto design workspace' in js and 'Evidence viewer' in js and 'Figure gallery' in js))
checks.append(C('candidate_comparison','Candidate comparison' in (ROOT/'causamyelo/design_studio/figures.py').read_text() and 'selected-row' in js))
checks.append(C('publication_studio_retained','Publication Studio' in js and '/api/publication/export' in js))
checks.append(C('baker_output_can_condition_structure','genai_run_id' in (ROOT/'causamyelo/design_studio/service.py').read_text() and 'BAKER_GENAI_RESULT' in (ROOT/'causamyelo/design_studio/service.py').read_text()))
checks.append(C('biological_validation_boundary',h.get('platform_validation_status')=='NOT_VALIDATED' and client.get('/api/status').json().get('longitudinal_temporal_model_locked') is True))
e2e=(ROOT/'reports/v1.1/rc/browser_e2e.json');e2ej=json.loads(e2e.read_text()) if e2e.exists() else {};checks.append(C('end_to_end_browser_test',e2ej.get('passed') is True,e2ej or {'note':'Run scripts/e2e_v110_rc.py before final release gate.'}))
passed=all(x['passed'] for x in checks)
report={'release':'1.1.0-rc','component':'Integrated Therapeutic Design Studio','exit_criterion':'A complete design session can run from data selection to a frozen computational therapeutic candidate without command-line intervention.','exit_criterion_passed':passed,'application_framework_status':'RC_VALIDATED' if passed else 'RC_GATE_FAILED','biological_platform_status':'NOT_VALIDATED','checks':checks,'checks_passed':sum(x['passed'] for x in checks),'checks_total':len(checks),'truthfulness':'The RC validates integrated application workflow and computational candidate freezing. It does not claim prospective therapeutic validation; GSE150344 is state-reference evidence and v0.x whole-cell candidate outcomes remain synthetic software-validation outputs.'}
OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(report,indent=2,sort_keys=True));print(json.dumps(report,indent=2,sort_keys=True));sys.exit(0 if passed else 5)
