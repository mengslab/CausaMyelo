from __future__ import annotations
from pathlib import Path
import json, os, subprocess, sys
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .projects import ProjectStore
from .registry import load_models
from .jobs import JobManager
from .publication import export_gse150344_reference_figure
from .theme import THEME
from .platform import releases as platform_releases, datasets as platform_datasets, dashboard as platform_dashboard, artifact_gallery
from causamyelo.genai.service import GenAIStudio
from causamyelo.design_studio import IntegratedDesignStudio, export_gallery, export_report

ROOT=Path(os.environ.get('CAUSAMYELO_ROOT',Path(__file__).resolve().parents[2])).resolve()
FRONTEND=ROOT/'frontend/dist'; WORKSPACE=Path(os.environ.get('CAUSAMYELO_WORKSPACE',ROOT/'workspace')).resolve()
PROJECTS=ProjectStore(WORKSPACE/'projects'); JOBS=JobManager(WORKSPACE/'jobs'); EXPORTS=WORKSPACE/'exports';EXPORTS.mkdir(parents=True,exist_ok=True)
GENAI=GenAIStudio(ROOT,JOBS); GENAI_RUNS=ROOT/'workspace/genai/runs';GENAI_RUNS.mkdir(parents=True,exist_ok=True)
DESIGN=IntegratedDesignStudio(ROOT,PROJECTS,JOBS,GENAI)

app=FastAPI(title='CausaMyelo',version='1.1.0',description='CausaMyelo Stable GitHub Research Platform API')
if FRONTEND.exists():app.mount('/static',StaticFiles(directory=FRONTEND),name='static')
if EXPORTS.exists():app.mount('/exports',StaticFiles(directory=EXPORTS),name='exports')
if GENAI_RUNS.exists():app.mount('/genai-files',StaticFiles(directory=GENAI_RUNS),name='genai-files')
if WORKSPACE.exists():app.mount('/design-files',StaticFiles(directory=WORKSPACE),name='design-files')
STABLE_FIGURES=ROOT/'reports/v1.1/stable/figures'
if STABLE_FIGURES.exists():app.mount('/stable-figures',StaticFiles(directory=STABLE_FIGURES),name='stable-figures')

class NewProject(BaseModel): name:str; description:str=''
class FigureRequest(BaseModel): project_id:str='gse150344-reference';preset:str='publication';title:str|None=None
class ReferenceBuildRequest(BaseModel):confirm_series_order_map:bool=False
class SourceInstallRequest(BaseModel):model_id:str;archive_path:str
class SourcePathRequest(BaseModel):model_id:str;source_path:str
class CheckpointRequest(BaseModel):model_id:str;path:str
class ResourcePathRequest(BaseModel):model_id:str;path:str
class GenAIRunRequest(BaseModel):
    model_id:str;project_id:str='gse150344-reference';task:str='design';input_path:str|None=None;execution_profile:str='auto';parameters:dict=Field(default_factory=dict);candidate_id:str|None=None
class EnvSetupRequest(BaseModel):model_id:str;confirm:bool=False
class DesignSessionCreate(BaseModel):project_id:str='gse150344-reference';name:str='Integrated therapeutic design session'
class DesignSessionConfig(BaseModel):car_fc_id:str|None=None;genai_model_id:str|None=None;genai_run_id:str|None=None;structure_source:str|None=None;objective_weights:dict=Field(default_factory=dict)
class DesignSelection(BaseModel):candidate_id:str

def read_json(path,default=None):
    try:return json.loads(Path(path).read_text())
    except Exception:return {} if default is None else default

@app.middleware('http')
async def frontend_cache_headers(request,call_next):
    response=await call_next(request);path=request.url.path
    if path=='/' or path.startswith('/static/') or (not path.startswith('/api/') and not path.startswith('/genai-files/')):
        response.headers['Cache-Control']='no-store, no-cache, must-revalidate, max-age=0';response.headers['Pragma']='no-cache';response.headers['Expires']='0'
    response.headers['X-CausaMyelo-Build']='1.1.0';return response

@app.get('/api/health')
def health():return {'ok':True,'release':'1.1.0','ui':'React/FastAPI','studio':'GitHub Research Platform','application_framework_status':'STABLE','platform_validation_status':'NOT_VALIDATED','frontend_build':'1.1.0'}

@app.get('/api/frontend-diagnostics')
def frontend_diagnostics():
    manifest=read_json(FRONTEND/'asset_manifest.json',{});checks={}
    for key in ('react_asset','react_dom_asset','app_asset'):
        rel=manifest.get(key);checks[key]={'path':rel,'exists':bool(rel and (FRONTEND/rel).exists()),'bytes':(FRONTEND/rel).stat().st_size if rel and (FRONTEND/rel).exists() else 0}
    return {'build':'1.1.0','assets':checks,'cache_policy':'no-store','manifest':manifest}

@app.get('/api/status')
def status():
    ref=read_json(ROOT/'reports/v1.0/reference/reference_status.json');gate=read_json(ROOT/'reports/v1.0/v1.0.0_release_gate.json')
    return {'release':'1.1.0','application_framework_status':'STABLE','reference':ref,'platform_validation_status':gate.get('platform_validation_status','NOT_VALIDATED'),'longitudinal_temporal_model_locked':True,'theme':THEME,'genai':{'studio':'Baker GenAI Studio','operational_targets':['NA-MPNN','PLACER']},'design_studio':{'studio':'Integrated Therapeutic Design Studio','end_to_end_no_code':True}}

@app.get('/api/projects')
def projects():return PROJECTS.list()
@app.post('/api/projects')
def create_project(req:NewProject):return PROJECTS.create(req.name,req.description)
@app.get('/api/projects/{project_id}')
def get_project(project_id:str):
    try:return PROJECTS.get(project_id)
    except FileNotFoundError:raise HTTPException(404,'Project not found')

@app.get('/api/datasets')
def datasets():
    return platform_datasets(ROOT)
@app.get('/api/datasets/GSE150344')
def gse150344():
    meta=read_json(ROOT/'data/real/gmp_reference/GSE150344.metadata.json')
    try:
        import pandas as pd;samples=pd.read_csv(ROOT/'data/real/gmp_reference/sample_map.csv').to_dict('records')
    except Exception:samples=[]
    return {'metadata':meta,'samples':samples,'reference_status':read_json(ROOT/'reports/v1.0/reference/reference_status.json'),'truthfulness':{'longitudinal':False,'donor_holdout':False,'prospective':False,'platform_validated':False}}
@app.get('/api/gmp/reference')
def gmp_reference():return {'status':read_json(ROOT/'reports/v1.0/reference/reference_status.json'),'component_gate':read_json(ROOT/'reports/v1.0/reference/reference_component_gate.json'),'metrics':read_json(ROOT/'models/gmp_reference/reference_metrics.json'),'transfer':read_json(ROOT/'models/gmp_reference/expanded_transfer_summary.json')}
@app.post('/api/gmp/reference/materialize-build')
def materialize_build(req:ReferenceBuildRequest):
    if not req.confirm_series_order_map:raise HTTPException(422,'Explicit confirmation of GEO series-order gem-group mapping is required.')
    h5=ROOT/'data/real/gmp_reference/GSE150344_filtered_gene_bc_matrices_h5.h5'
    def work():
        if not h5.exists():subprocess.run([sys.executable,str(ROOT/'scripts/fetch_gse150344.py'),'--output',str(h5)],cwd=ROOT,check=True)
        subprocess.run([sys.executable,str(ROOT/'scripts/build_gse150344_reference.py'),'--h5',str(h5),'--confirm-series-order-map'],cwd=ROOT,check=True);subprocess.run([sys.executable,str(ROOT/'scripts/run_reference_stable.py')],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
        return {'reference_status':read_json(ROOT/'reports/v1.0/reference/reference_status.json'),'h5':str(h5.relative_to(ROOT))}
    return JOBS.submit('gse150344_materialize_build',work,req.model_dump())

@app.get('/api/models')
def models():return load_models(ROOT,GENAI)
@app.get('/api/jobs')
def jobs():return JOBS.list()
@app.get('/api/jobs/{job_id}')
def job(job_id:str):
    try:return JOBS.get(job_id)
    except FileNotFoundError:raise HTTPException(404,'Job not found')

# Baker GenAI Studio
@app.get('/api/genai/adapters')
def genai_adapters():return GENAI.model_descriptors()
@app.get('/api/genai/environment')
def genai_environment():return GENAI.environment_report()
@app.get('/api/genai/discover')
def genai_discover():return {'archives':GENAI.envm.discover_archives()}
@app.post('/api/genai/source/install')
def genai_install_source(req:SourceInstallRequest):
    try:return GENAI.install_archive(req.model_id,req.archive_path)
    except (KeyError,FileNotFoundError,ValueError,RuntimeError) as e:raise HTTPException(422,str(e))
@app.post('/api/genai/source/path')
def genai_source_path(req:SourcePathRequest):
    try:return GENAI.envm.set_source_path(req.model_id,req.source_path)
    except Exception as e:raise HTTPException(422,str(e))
@app.post('/api/genai/environment/setup')
def genai_setup_environment(req:EnvSetupRequest):
    if not req.confirm:raise HTTPException(422,'Environment creation requires explicit confirmation because it can download/install large dependencies.')
    try:return GENAI.setup_environment(req.model_id)
    except Exception as e:raise HTTPException(422,str(e))

@app.get('/api/genai/environment/{model_id}/instructions')
def genai_instructions(model_id:str):
    if model_id not in GENAI.adapters:raise HTTPException(404,'Unknown model')
    return GENAI.setup_instructions(model_id)
@app.post('/api/genai/checkpoint/register')
def genai_checkpoint(req:CheckpointRequest):
    try:return GENAI.envm.register_checkpoint(req.model_id,req.path)
    except Exception as e:raise HTTPException(422,str(e))
@app.post('/api/genai/container/register')
def genai_container(req:ResourcePathRequest):
    try:return GENAI.envm.set_container_image(req.model_id,req.path)
    except Exception as e:raise HTTPException(422,str(e))
@app.post('/api/genai/database/register')
def genai_database(req:ResourcePathRequest):
    try:return GENAI.envm.set_database_root(req.model_id,req.path)
    except Exception as e:raise HTTPException(422,str(e))
@app.post('/api/genai/preview')
def genai_preview(req:GenAIRunRequest):
    try:return GENAI.preview(req.model_dump())
    except Exception as e:raise HTTPException(422,str(e))
@app.post('/api/genai/run')
def genai_run(req:GenAIRunRequest):
    try:PROJECTS.get(req.project_id)
    except FileNotFoundError:raise HTTPException(404,'Project not found')
    try:return GENAI.submit(req.model_dump())
    except Exception as e:raise HTTPException(422,str(e))
@app.get('/api/genai/runs')
def genai_runs():return GENAI.runs_list()
@app.get('/api/genai/evidence')
def genai_evidence():return GENAI.ledger.list()


# v1.1.0-rc Integrated Therapeutic Design Studio
@app.get('/api/design/context')
def design_context(): return DESIGN.context()
@app.get('/api/design/sessions')
def design_sessions(): return DESIGN.list()
@app.post('/api/design/sessions')
def design_create(req:DesignSessionCreate):
    try:return DESIGN.create(req.project_id,req.name)
    except FileNotFoundError:raise HTTPException(404,'Project not found')
@app.get('/api/design/sessions/{session_id}')
def design_get(session_id:str):
    try:return DESIGN.get(session_id)
    except FileNotFoundError:raise HTTPException(404,'Design session not found')
@app.post('/api/design/sessions/{session_id}/configure')
def design_configure(session_id:str,req:DesignSessionConfig):
    try:return DESIGN.configure(session_id,req.model_dump(exclude_none=True))
    except (FileNotFoundError,ValueError) as e:raise HTTPException(422,str(e))
@app.post('/api/design/sessions/{session_id}/evaluate')
def design_evaluate(session_id:str):
    try:return DESIGN.evaluate(session_id)
    except (FileNotFoundError,ValueError) as e:raise HTTPException(422,str(e))
@app.post('/api/design/sessions/{session_id}/select')
def design_select(session_id:str,req:DesignSelection):
    try:return DESIGN.select(session_id,req.candidate_id)
    except (FileNotFoundError,ValueError) as e:raise HTTPException(422,str(e))
@app.post('/api/design/sessions/{session_id}/freeze')
def design_freeze(session_id:str):
    try:return DESIGN.freeze(session_id)
    except (FileNotFoundError,ValueError,KeyError) as e:raise HTTPException(422,str(e))
@app.post('/api/design/sessions/{session_id}/figures')
def design_figures(session_id:str):
    try:
        ss=DESIGN.get(session_id); result=export_gallery(ROOT,ss); ss['figure_bundle_ref']=result['bundle_ref']; DESIGN._save(ss); return result
    except (FileNotFoundError,ValueError) as e:raise HTTPException(422,str(e))
@app.post('/api/design/sessions/{session_id}/report')
def design_report(session_id:str):
    try:
        ss=DESIGN.get(session_id); prov=DESIGN.provenance(session_id); result=export_report(ROOT,ss,prov,DESIGN.evidence(session_id)); ss['report_ref']=result['report_ref']; DESIGN._save(ss); return result
    except (FileNotFoundError,ValueError) as e:raise HTTPException(422,str(e))
@app.get('/api/design/sessions/{session_id}/evidence')
def design_evidence(session_id:str): return DESIGN.evidence(session_id)
@app.get('/api/design/sessions/{session_id}/provenance')
def design_provenance(session_id:str):
    try:return DESIGN.provenance(session_id)
    except FileNotFoundError:raise HTTPException(404,'Design session not found')
@app.get('/api/design/performance')
def design_performance():return DESIGN.performance()


# v1.1.0 stable consolidated platform atlas / production dashboards
@app.get('/api/platform/dashboard')
def stable_dashboard(): return platform_dashboard(ROOT)
@app.get('/api/platform/releases')
def stable_releases(): return platform_releases(ROOT)
@app.get('/api/platform/artifacts')
def stable_artifacts(): return artifact_gallery(ROOT)
@app.get('/api/platform/backend-smoke')
def stable_backend_smoke(): return read_json(ROOT/'reports/v1.1/stable/backend_smoke_tests.json',{})
@app.get('/api/platform/stable-gate')
def stable_gate(): return read_json(ROOT/'reports/v1.1/stable/v1.1.0-stable_exit_criterion.json',{})
@app.get('/api/platform/figures')
def stable_figures(): return read_json(ROOT/'reports/v1.1/stable/figures/figure_manifest.json',{})

@app.get('/api/publication/presets')
def presets():return [{'id':'publication','label':'Publication · vector + 600 dpi','formats':['svg','pdf','png'],'dpi':600},{'id':'presentation','label':'Presentation preview','formats':['png'],'dpi':220}]
@app.post('/api/publication/export')
def export(req:FigureRequest):
    try:PROJECTS.get(req.project_id)
    except FileNotFoundError:raise HTTPException(404,'Project not found')
    return JOBS.submit('publication_export',lambda:export_gse150344_reference_figure(ROOT,EXPORTS,req.project_id,req.preset,req.title),req.model_dump())
@app.get('/api/publication/bundles')
def bundles():
    out=[]
    for d in sorted(EXPORTS.glob('GSE150344_GMP_state_reference_*'),key=lambda p:p.stat().st_mtime,reverse=True):
        if d.is_dir():out.append({'bundle_name':d.name,'url':f'/exports/{d.name}/','files':[p.name for p in sorted(d.iterdir()) if p.is_file()]})
    return out

@app.get('/')
def index():
    f=FRONTEND/'index.html'
    if not f.exists():raise HTTPException(500,'Frontend distribution missing')
    return FileResponse(f)
@app.get('/{path:path}')
def spa(path:str):
    if path.startswith('api/') or path.startswith('exports/') or path.startswith('static/') or path.startswith('genai-files/'):raise HTTPException(404)
    return FileResponse(FRONTEND/'index.html')
