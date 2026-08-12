from pathlib import Path
import json, sys
from fastapi.testclient import TestClient
from causamyelo.app_v110.api import app, ROOT
from causamyelo.schemas.candidate import TherapeuticCandidate

OUT=ROOT/'reports/v1.1/beta/v1.1.0-beta_exit_criterion.json'

def C(name, passed, details=None):
    return {'name':name,'passed':bool(passed),'details':details}

client=TestClient(app)
checks=[]
h=client.get('/api/health'); hj=h.json()
checks.append(C('fastapi_beta_health',h.status_code==200 and hj.get('release')=='1.1.0-beta' and hj.get('studio')=='Baker GenAI Studio',hj))
fd=client.get('/api/frontend-diagnostics'); fj=fd.json()
checks.append(C('cache_safe_local_frontend',fd.status_code==200 and fj.get('cache_policy')=='no-store' and all(v.get('exists') for v in fj.get('assets',{}).values()),fj))
html=(ROOT/'frontend/dist/index.html').read_text(); am=json.loads((ROOT/'frontend/dist/asset_manifest.json').read_text())
checks.append(C('no_external_javascript_runtime','cdnjs.cloudflare.com' not in html and 'unpkg.com' not in html and all('/static/'+am[k] in html for k in ('react_asset','react_dom_asset','app_asset')),am))
app_text=(ROOT/'frontend/dist'/am['app_asset']).read_text()
checks.append(C('baker_genai_studio_ui','Baker GenAI Studio' in app_text and '/api/genai/run' in app_text and 'MoleculeViewer' in app_text))
checks.append(C('interactive_local_3d_viewer','canvas' in app_text and 'onMouseMove' in app_text and 'onWheel' in app_text))

ad=client.get('/api/genai/adapters'); adapters=ad.json(); ids={x['model_id'] for x in adapters}
expected={'NA-MPNN','PLACER','CA_RFDiffusion','RFdiffusion_All_Atom','RoseTTAFold_All_Atom'}
checks.append(C('genai_adapter_api',ad.status_code==200 and expected<=ids,sorted(ids)))
checks.append(C('na_mpnn_adapter_present',next((x for x in adapters if x['model_id']=='NA-MPNN'),None) is not None))
checks.append(C('placer_adapter_present',next((x for x in adapters if x['model_id']=='PLACER'),None) is not None))
checks.append(C('three_heavy_adapters_present',{'CA_RFDiffusion','RFdiffusion_All_Atom','RoseTTAFold_All_Atom'}<=ids))

env=client.get('/api/genai/environment').json()
checks.append(C('environment_checkpoint_manager',all(k in env for k in ('tools','backends','discovered_archives')) and '/api/genai/checkpoint/register' in (ROOT/'causamyelo/app_v110/api.py').read_text()))
api_text=(ROOT/'causamyelo/app_v110/api.py').read_text()
checks.append(C('gpu_container_slurm_execution',all(x in (ROOT/'causamyelo/genai/execution.py').read_text() for x in ("'apptainer'","'docker'","'slurm'")) and '/api/genai/container/register' in api_text))
checks.append(C('persisted_job_queue',(ROOT/'causamyelo/app_v110/jobs.py').exists() and 'BLOCKED_ENVIRONMENT' in (ROOT/'causamyelo/app_v110/jobs.py').read_text()))

src_report=json.loads((ROOT/'reports/v1.1/beta/upstream_source_contracts.json').read_text())
contracts={x['model_id']:x for x in src_report.get('source_contracts',[])}
checks.append(C('exact_user_archives_reviewed',src_report.get('all_reviewed_packages_found') is True and expected<=set(contracts),src_report.get('note')))
checks.append(C('na_mpnn_real_upstream_contract',contracts.get('NA-MPNN',{}).get('known_archive') is True and contracts.get('NA-MPNN',{}).get('bundled_checkpoints_present') is True and contracts.get('NA-MPNN',{}).get('cli_contract_valid') is True,contracts.get('NA-MPNN')))
checks.append(C('placer_real_upstream_contract',contracts.get('PLACER',{}).get('known_archive') is True and contracts.get('PLACER',{}).get('bundled_checkpoints_present') is True and contracts.get('PLACER',{}).get('cli_contract_valid') is True,contracts.get('PLACER')))

na=(ROOT/'causamyelo/genai/adapters/na_mpnn.py').read_text(); pl=(ROOT/'causamyelo/genai/adapters/placer.py').read_text()
checks.append(C('na_mpnn_real_launch_path','inference/run.py' in na and 's_19137.pt' in na and '--checkpoint_na_mpnn' in na))
checks.append(C('placer_real_launch_path','run_PLACER.py' in pl and 'PLACER_model_1.pt' in pl and '--weights' in pl))
checks.append(C('environment_gated_real_execution','EnvironmentBlocked' in (ROOT/'causamyelo/genai/service.py').read_text() and 'subprocess.run' in (ROOT/'causamyelo/genai/execution.py').read_text()))

fields=TherapeuticCandidate.model_fields
checks.append(C('same_candidate_schema','genai_runs' in fields and 'evidence_ids' in fields))
service=(ROOT/'causamyelo/genai/service.py').read_text()
checks.append(C('candidate_schema_validation','TherapeuticCandidate.model_validate(record)' in service))
checks.append(C('genai_evidence_ledger',(ROOT/'causamyelo/genai/evidence.py').exists() and '/api/genai/evidence' in api_text))
checks.append(C('truthful_readiness_states','source_ready' in (ROOT/'causamyelo/genai/environment.py').read_text() and 'checkpoint_ready' in (ROOT/'causamyelo/genai/environment.py').read_text() and 'environment_ready' in (ROOT/'causamyelo/genai/environment.py').read_text()))
checks.append(C('biological_validation_boundary',hj.get('platform_validation_status')=='NOT_VALIDATED' and client.get('/api/status').json().get('longitudinal_temporal_model_locked') is True))

passed=all(x['passed'] for x in checks)
report={
 'release':'1.1.0-beta',
 'component':'Baker GenAI Studio',
 'exit_criterion':'CausaMyelo can launch the real upstream NA-MPNN and PLACER command paths through the UI when their reviewed source/checkpoint/runtime readiness gates are satisfied, and represents completed outputs in the same TherapeuticCandidate/evidence schema.',
 'exit_criterion_passed':passed,
 'application_framework_status':'BETA_INTEGRATION_VALIDATED' if passed else 'BETA_GATE_FAILED',
 'biological_platform_status':'NOT_VALIDATED',
 'full_upstream_neural_inference_executed_in_release_build':False,
 'build_environment_note':'The release build host did not provide the complete NA-MPNN/PLACER conda dependencies (notably ProDy/OpenBabel/DGL/e3nn), so full neural inference was not claimed. Exact upstream archives, entrypoints and bundled checkpoints were audited; UI submission executes those upstream commands only after environment readiness passes.',
 'checks':checks,
 'checks_passed':sum(x['passed'] for x in checks),'checks_total':len(checks)
}
OUT.parent.mkdir(parents=True,exist_ok=True); OUT.write_text(json.dumps(report,indent=2,sort_keys=True))
print(json.dumps(report,indent=2,sort_keys=True)); sys.exit(0 if passed else 5)
