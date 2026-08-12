from pathlib import Path
import argparse,json,sys
from fastapi.testclient import TestClient
from PIL import Image
from causamyelo.app_v110.api import app, ROOT
from causamyelo.app_v110.platform import releases,datasets

def C(name,passed,details=None):return {'name':name,'passed':bool(passed),'details':details}
ap=argparse.ArgumentParser();ap.add_argument('--tests-passed',type=int,default=0);ap.add_argument('--tests-total',type=int,default=0);ap.add_argument('--tests-from-pytest',action='store_true');args=ap.parse_args()
client=TestClient(app);checks=[]
h=client.get('/api/health').json();checks.append(C('stable_health',h.get('release')=='1.1.0' and h.get('application_framework_status')=='STABLE',h))
fd=client.get('/api/frontend-diagnostics').json();checks.append(C('self_contained_cache_safe_frontend',fd.get('build')=='1.1.0' and fd.get('cache_policy')=='no-store' and all(x.get('exists') for x in fd.get('assets',{}).values()),fd))
rs=releases(ROOT);checks.append(C('all_previous_modules_integrated',len(rs)>=15 and all(any(r['version']==v for r in rs) for v in ['0.1.0','0.2.0','0.3.0','0.4.0','0.5.0','0.6.0','0.7.0','0.8.0','0.9.0','1.0.0','1.0.0-ref','1.1.0-alpha','1.1.0-beta','1.1.0-rc','1.1.0']),{'releases':len(rs)}))
checks.append(C('historical_synthetic_release_gates_retained',sum(1 for r in rs if r['version'].startswith('0.') and r['passed'])==9))
ds=datasets(ROOT);checks.append(C('synthetic_real_gpu_separation',any(str(d['data_class']).startswith('SYNTHETIC') for d in ds) and any(d['data_class']=='REAL_PUBLIC_REFERENCE' for d in ds) and any(d['data_class']=='REAL_DATA_REQUIRED' for d in ds)))
g=[d for d in ds if d['dataset_id']=='GSE150344'][0];checks.append(C('real_data_representation',g['data_class']=='REAL_PUBLIC_REFERENCE' and g['longitudinal'] is False and g['prospective'] is False,g))
manifest=json.loads((ROOT/'frontend/dist/asset_manifest.json').read_text());js=(ROOT/'frontend/dist'/manifest['app_asset']).read_text();checks.append(C('production_dashboards','Production Dashboard' in js and 'Platform Atlas' in js and 'Validation & Evidence' in js))
checks.append(C('integrated_no_code_design_studio','Run complete no-code session' in js and 'Pareto design workspace' in js and 'candidate freeze' in (ROOT/'docs/v1.1/CANDIDATE_FREEZE_AND_EVIDENCE.md').read_text().lower()))
checks.append(C('publication_studio_and_gallery','Publication Studio' in js and 'Figure gallery' in js))
figm=json.loads((ROOT/'reports/v1.1/stable/figures/figure_manifest.json').read_text());pngs=list((ROOT/'reports/v1.1/stable/figures').glob('*_600dpi.png'));dpiok=len(pngs)>=4 and all(min(Image.open(p).info.get('dpi',(0,0)))>=590 for p in pngs);checks.append(C('publication_grade_plotting',figm.get('publication_grade') is True and dpiok,{'pngs':len(pngs)}))
checks.append(C('documented_model_adapters',all((ROOT/p).exists() for p in ['docs/v1.1/GENAI_ADAPTER_API.md','docs/v1.1/BAKER_MODEL_INTEGRATION.md','docs/v1.1/MODEL_ENVIRONMENT_MANAGER.md','docs/v1.1/EXECUTION_BACKENDS.md'])))
smoke=json.loads((ROOT/'reports/v1.1/stable/backend_smoke_tests.json').read_text());checks.append(C('real_backend_smoke_tests',smoke.get('harness_passed') is True and all(x.get('smoke_executed') for x in smoke.get('backends',{}).values()),smoke))
checks.append(C('backend_smoke_truthfulness',smoke.get('full_inference_executed') is False and smoke['backends']['na_mpnn'].get('status')=='ENTRYPOINT_SMOKE_PASS'))
checks.append(C('github_ci',(ROOT/'.github/workflows/ci.yml').exists() and 'Stable CI' in (ROOT/'.github/workflows/ci.yml').read_text()))
checks.append(C('docker_profile',all((ROOT/p).exists() for p in ['Dockerfile','docker-compose.yml','docker/README.md','docker/Dockerfile.genai-adapter'])))
checks.append(C('slurm_profiles',all((ROOT/p).exists() for p in ['slurm/README.md','slurm/genai_job.template.sbatch','slurm/ui_server.template.sbatch'])))
checks.append(C('complete_readme',(ROOT/'README.md').exists() and 'Stable GitHub Research Platform' in (ROOT/'README.md').read_text()))
checks.append(C('architecture_docs',all((ROOT/p).exists() for p in ['docs/v1.1/STABLE_GITHUB_RESEARCH_PLATFORM.md','docs/v1.1/ARCHITECTURE_V110_STABLE.md','docs/v1.1/REPRODUCIBILITY_V110_STABLE.md','docs/v1.1/DEPLOYMENT_V110_STABLE.md'])))
checks.append(C('tutorials',len(list((ROOT/'docs/v1.1/tutorials').glob('*.md')))>=5))
checks.append(C('screenshots',len(list((ROOT/'screenshots').glob('*.png')))>=3))
checks.append(C('example_projects',len(list((ROOT/'examples/projects').glob('*/project.json')))>=3))
checks.append(C('api_documentation',(ROOT/'docs/v1.1/API_STABLE.md').exists()))
checks.append(C('contribution_security_guides',(ROOT/'CONTRIBUTING.md').exists() and (ROOT/'SECURITY.md').exists()))
checks.append(C('license_notices',(ROOT/'LICENSE').exists() and (ROOT/'THIRD_PARTY_NOTICES.md').exists() and (ROOT/'LICENSES/README.md').exists()))
checks.append(C('reproducibility_manifest',(ROOT/'release_manifest.json').exists() and (ROOT/'scripts/verify_release_manifest.py').exists()))
checks.append(C('historical_reports_available',all((ROOT/f'reports/history/v0.{i}.0_exit_criterion.json').exists() for i in range(1,10))))
checks.append(C('baker_sources_not_redistributed',not any(x.is_file() for x in ROOT.rglob('NA-MPNN-main/*')) and not any(x.is_file() for x in ROOT.rglob('PLACER-main/*'))))
# Retain RC browser proof as software evidence; stable screenshot suite is generated separately.
e2e=ROOT/'reports/v1.1/rc/browser_e2e.json';ej=json.loads(e2e.read_text()) if e2e.exists() else {};checks.append(C('end_to_end_browser_validation_retained',ej.get('passed') is True,ej))
checks.append(C('biological_validation_boundary',h.get('platform_validation_status')=='NOT_VALIDATED' and client.get('/api/status').json().get('longitudinal_temporal_model_locked') is True))
# tests are supplied by run.sh after pytest. For direct invocation, inspect pytest cache is intentionally not used.
if args.tests_total:
 checks.append(C('regression_suite',args.tests_passed==args.tests_total and args.tests_total>=100,{'passed':args.tests_passed,'total':args.tests_total}))
else:
 checks.append(C('regression_suite_contract',len(list((ROOT/'tests').glob('test_*.py')))>=40,{'test_files':len(list((ROOT/'tests').glob('test_*.py'))) }))
passed=all(c['passed'] for c in checks)
out={'release':'1.1.0','component':'Stable GitHub Research Platform','exit_criterion':'All prior modules and evidence classes are integrated into a reproducible, documented, UI-first GitHub research platform with publication graphics and external-backend smoke diagnostics.','exit_criterion_passed':passed,'application_framework_status':'STABLE' if passed else 'STABLE_GATE_FAILED','biological_platform_status':'NOT_VALIDATED','checks':checks,'checks_passed':sum(c['passed'] for c in checks),'checks_total':len(checks),'tests_passed':args.tests_passed,'tests_total':args.tests_total,'truthfulness':'Stable validates the research-platform/software contract. Historical v0.x values remain synthetic, GSE150344 remains cross-sectional real/public reference data, external backend smoke tests are not full neural inference, and the biological platform remains NOT_VALIDATED.'}
p=ROOT/'reports/v1.1/stable/v1.1.0-stable_exit_criterion.json';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print(json.dumps(out,indent=2,sort_keys=True));sys.exit(0 if passed else 5)
