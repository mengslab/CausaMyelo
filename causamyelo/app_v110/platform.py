from __future__ import annotations
from pathlib import Path
import json, re

RELEASE_CATALOG = [
    {"version":"0.1.0","name":"GMP Data & State Foundation","module":"GMP State","data_class":"SYNTHETIC_DEMO","mode":"CPU_CORE","summary":"Unified GMP schema, multimodal ingestion, state representation and held-out donor baselines.","report":"reports/history/v0.1.0_exit_criterion.json"},
    {"version":"0.2.0","name":"ER/UPR Metabolic Clock","module":"Temporal / Metabolic Clock","data_class":"SYNTHETIC_DEMO","mode":"CPU_CORE","summary":"History-aware ER/UPR, redox, mitochondrial, lipid and 12h/24h temporal feature model.","report":"reports/history/v0.2.0_exit_criterion.json"},
    {"version":"0.3.0","name":"Dynamic Virtual GMP","module":"Virtual GMP","data_class":"SYNTHETIC_DEMO","mode":"CPU_CORE","summary":"Irregular-time latent GMP dynamics, donor latents, counterfactual rollouts and conformal uncertainty.","report":"reports/history/v0.3.0_exit_criterion.json"},
    {"version":"0.4.0","name":"Causal Perturbation Engine","module":"Perturbation","data_class":"SYNTHETIC_DEMO","mode":"CPU_CORE","summary":"CRISPRi/a, pharmacology, dose, timing, combination and signed causal-graph intervention modeling.","report":"reports/history/v0.4.0_exit_criterion.json"},
    {"version":"0.5.0","name":"Generative Metabolic Clock","module":"Generative Clock","data_class":"SYNTHETIC_PROSPECTIVE","mode":"CPU_CORE","summary":"Generate UPR/redox/metabolic/cytokine temporal programs and evaluate frozen candidates on unseen synthetic donors.","report":"reports/history/v0.5.0_exit_criterion.json"},
    {"version":"0.6.0","name":"Generative CAR-GMP","module":"CAR-GMP","data_class":"SYNTHETIC_PROSPECTIVE","mode":"CPU_CORE","summary":"Joint CAR architecture and metabolic-state generation for manufacturing and differentiated myeloid function.","report":"reports/history/v0.6.0_exit_criterion.json"},
    {"version":"0.7.0","name":"Generative CAR-Fc","module":"CAR-Fc","data_class":"SYNTHETIC_PROSPECTIVE","mode":"CPU_CORE","summary":"CAR-Fc architecture, FcR profile, glyco-state, routing, persistence and liability-aware generation.","report":"reports/history/v0.7.0_exit_criterion.json"},
    {"version":"0.8.0","name":"Generative Therapeutics","module":"Therapeutics","data_class":"SYNTHETIC_PROSPECTIVE","mode":"CPU_CORE","summary":"Small-molecule/protein/regulatory/combination/schedule generation prioritized by whole Virtual GMP state.","report":"reports/history/v0.8.0_exit_criterion.json"},
    {"version":"0.9.0","name":"Digital Tumor / Closed Loop","module":"Spatial Tumor","data_class":"SYNTHETIC_PROSPECTIVE","mode":"CPU_CORE","summary":"Spatial tumor graph, gradients, GMP migration, host APC interactions, active learning and LIMS/ELN loop.","report":"reports/history/v0.9.0_exit_criterion.json"},
    {"version":"1.0.0","name":"Prospective Validation Gate","module":"Evidence / Validation","data_class":"REAL_EVIDENCE_GATE","mode":"CPU_CORE","summary":"Strict real-data/prospective gate, negative results, uncertainty, replication and immutable evidence ledger.","report":"reports/v1.0/v1.0.0_release_gate.json"},
    {"version":"1.0.0-ref","name":"GSE150344 GMP-State Reference","module":"Real GMP State","data_class":"REAL_PUBLIC_REFERENCE","mode":"REAL_DATA","summary":"Real public mouse HSPC/GMP state anchor and held-out SCF/2i transfer layer; explicitly non-longitudinal.","report":"reports/v1.0/reference/reference_status.json"},
    {"version":"1.1.0-alpha","name":"CausaMyelo UX","module":"Application UX","data_class":"SOFTWARE_VALIDATION","mode":"CPU_CORE","summary":"React/FastAPI UI, project system, GSE explorer, GMP State explorer and Publication Studio.","report":"reports/v1.1/v1.1.0-alpha_exit_criterion.json"},
    {"version":"1.1.0-beta","name":"Baker GenAI Studio","module":"Generative AI Runtime","data_class":"EXTERNAL_BACKEND","mode":"GPU_EXTERNAL","summary":"Typed Baker/IPD adapters, job orchestration, checkpoint/environment manager and molecular viewer.","report":"reports/v1.1/beta/v1.1.0-beta_exit_criterion.json"},
    {"version":"1.1.0-rc","name":"Integrated Therapeutic Design Studio","module":"Integrated Design","data_class":"SOFTWARE_VALIDATION","mode":"CPU_CORE+OPTIONAL_GPU","summary":"No-code GMP → CAR/CAR-Fc → GenAI → structure → Virtual GMP → Pareto → freeze/report workflow.","report":"reports/v1.1/rc/v1.1.0-rc_exit_criterion.json"},
    {"version":"1.1.0","name":"GitHub Research Platform","module":"Stable Platform","data_class":"SOFTWARE_VALIDATION","mode":"CPU_CORE+OPTIONAL_GPU","summary":"Consolidated stable research platform integrating all historical modules, data classes, dashboards and deployment profiles.","report":"reports/v1.1/stable/v1.1.0-stable_exit_criterion.json"},
]

KEY_METRICS = {
    "0.1.0":[("Balanced accuracy",["population_reproduction","value"]),("Trajectory R²",["trajectory_reproduction","value"])],
    "0.2.0":[("Dynamic feature count",["feature_contract","dynamic_clock_feature_count"]),("Expansion dynamic R²",["heldout_future_prediction","expansion_dynamic_r2"]),("Differentiation dynamic R²",["heldout_future_prediction","differentiation_dynamic_r2"])],
    "0.3.0":[("Held-out rollout R²",["metrics","heldout_free_rollout","mean_r2"]),("Unseen intervention R²",["metrics","unseen_intervention_rollout","mean_r2"])],
    "0.4.0":[("Mean perturbation R²",["metrics","mean_r2"]),("Unseen rollout R²",["metrics","unseen_intervention_rollout_mean_r2"])],
    "0.5.0":[("Frozen programs",["gate_checks","frozen_candidate_count"]),("Joint winners",["gate_checks","joint_winner_count"])],
    "0.6.0":[("Top-3 min-axis gain",["top3_portfolio_min_axis_gain_vs_best_baselines"])],
    "0.7.0":[("Top-3 routing gain",["top3_mean_routing_gain_vs_best_baseline"])],
    "0.8.0":[("Whole-cell advantage",["portfolio_comparison","whole_cell_advantage"]),("Whole-cell state gain",["portfolio_comparison","whole_cell_mean_therapeutic_state_gain"])],
    "0.9.0":[("Spatial mean R²",["metrics","spatial","mean_r2"]),("R² gain vs intrinsic",["metrics","mean_r2_gain_vs_intrinsic"]),("Closed-loop experiments",["closed_loop","selected_experiments"])],
}

def _read(path: Path, default=None):
    try:return json.loads(path.read_text())
    except Exception:return {} if default is None else default

def _dig(d, path):
    for k in path:
        if not isinstance(d,dict) or k not in d:return None
        d=d[k]
    return d

def _find_numeric(d, pattern):
    rx=re.compile(pattern,re.I); out=[]
    def walk(x,p=''):
        if isinstance(x,dict):
            for k,v in x.items():walk(v,p+'.'+k if p else k)
        elif isinstance(x,(int,float)) and not isinstance(x,bool) and rx.search(p):out.append((p,x))
    walk(d);return out

def releases(root: str|Path):
    root=Path(root);out=[]
    for base in RELEASE_CATALOG:
        x=dict(base); rep=root/base['report']; d=_read(rep,{})
        if base['version']=="1.0.0":
            passed=bool(d.get('exit_criterion_passed',False)); status=d.get('platform_validation_status','NOT_VALIDATED')
        elif base['version']=="1.0.0-ref":
            passed=bool(d.get('reference_model_built',False)); status=d.get('state','REFERENCE_METADATA_READY')
        elif base['version']=="1.1.0":
            passed=bool(d.get('exit_criterion_passed',False));status=d.get('application_framework_status','BUILDING')
        else:
            passed=bool(d.get('exit_criterion_passed',d.get('passed',False)));status='PASS' if passed else 'NOT_RUN'
        x.update({'report_exists':rep.exists(),'report_path':base['report'],'passed':passed,'status':status})
        metrics=[]
        for label,path in KEY_METRICS.get(base['version'],[]):
            v=_dig(d,path)
            if v is not None:metrics.append({'label':label,'value':v})
        if not metrics and d:
            for p,v in _find_numeric(d,r'(mean_r2|balanced_accuracy|tests_passed|checks_passed|selected_experiments|whole_cell_advantage)')[:3]:metrics.append({'label':p.split('.')[-1].replace('_',' '),'value':v})
        x['key_metrics']=metrics;out.append(x)
    return out

def datasets(root: str|Path):
    root=Path(root); rels=[r for r in releases(root) if r['version'].startswith('0.')]
    synthetic=[{'dataset_id':f"causamyelo_demo_v{r['version']}",'name':r['name']+' synthetic benchmark','source':'CausaMyelo bundled deterministic demo','species':'synthetic','modality':'multimodal / release-specific','data_class':r['data_class'],'design':'SYNTHETIC_BENCHMARK','role':r['module'],'local_present':True,'longitudinal':'synthetic where applicable','prospective':'synthetic model-freeze semantics only','platform_validation':False,'release':r['version'],'data_path':f"data/demo/history/v{r['version']}"} for r in rels]
    meta=_read(root/'data/real/gmp_reference/GSE150344.metadata.json',{}); ref=_read(root/'reports/v1.0/reference/reference_status.json',{})
    out=[{'dataset_id':'GSE150344','name':meta.get('title','GSE150344 GMP-state reference'),'source':'NCBI GEO','species':meta.get('organism','Mus musculus'),'modality':'scRNA-seq','data_class':'REAL_PUBLIC_REFERENCE','design':'CROSS_SECTIONAL','role':'GMP_STATE_REFERENCE','local_present':bool(ref.get('real_h5_present')),'reference_model_built':bool(ref.get('reference_model_built')),'longitudinal':False,'prospective':False,'platform_validation':False,'release':'1.0.0-ref'}]
    out.extend(synthetic)
    out.append({'dataset_id':'cycle1_longitudinal_gmp','name':'Cycle-1 longitudinal GMP measurement contract','source':'user/laboratory data required','species':'mouse or human, user-defined','modality':'longitudinal expansion + ER/UPR + metabolic + functional','data_class':'REAL_DATA_REQUIRED','design':'LONGITUDINAL_PROSPECTIVE','role':'TEMPORAL_MODEL_FREEZE_INPUT','local_present':(root/'data/real/cycle1/input/gmp_longitudinal.csv').exists(),'longitudinal':True,'prospective':True,'platform_validation':False,'release':'1.0.0'})
    return out

def dashboard(root: str|Path):
    root=Path(root); rs=releases(root); ds=datasets(root)
    smoke=_read(root/'reports/v1.1/stable/backend_smoke_tests.json',{})
    return {
      'release':'1.1.0','application_framework_status':'STABLE' if _read(root/'reports/v1.1/stable/v1.1.0-stable_exit_criterion.json',{}).get('exit_criterion_passed') else 'BUILDING',
      'biological_platform_status':_read(root/'reports/v1.0/v1.0.0_release_gate.json',{}).get('platform_validation_status','NOT_VALIDATED'),
      'release_modules_total':len(rs),'historical_synthetic_modules_passed':sum(1 for r in rs if r['version'].startswith('0.') and r['passed']),
      'synthetic_datasets':sum(1 for d in ds if str(d['data_class']).startswith('SYNTHETIC')),'real_public_datasets':sum(1 for d in ds if d['data_class']=='REAL_PUBLIC_REFERENCE'),
      'prospective_real_datasets_present':sum(1 for d in ds if d['data_class']=='REAL_DATA_REQUIRED' and d['local_present']),
      'backend_smoke':smoke,'separation':{'synthetic_root':'data/demo','real_root':'data/real','genai_runtime_root':'workspace/genai','rule':'Synthetic software-validation results never satisfy real/prospective biological gates.'}
    }

def artifact_gallery(root: str|Path):
    root=Path(root); out=[]
    patterns=[('Synthetic validation','reports/*.csv'),('Historical gates','reports/history/*.json'),('Stable figures','reports/v1.1/stable/figures/*'),('RC figures','examples/design_studio_rc/figure_gallery/*'),('Publication example','examples/publication/GSE150344_reference_metadata_only/*')]
    for group,pat in patterns:
        for p in sorted(root.glob(pat)):
            if p.is_file(): out.append({'group':group,'name':p.name,'path':str(p.relative_to(root)),'bytes':p.stat().st_size,'ext':p.suffix.lower()})
    return out[:500]
