from __future__ import annotations
from pathlib import Path
from datetime import datetime, timezone
from typing import Any
import hashlib, json, math, time, uuid

import numpy as np

from causamyelo.schemas.candidate import TherapeuticCandidate


def now():
    return datetime.now(timezone.utc).isoformat()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()


def atomic_json(path: Path, obj: Any):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(obj, indent=2, sort_keys=True))
    tmp.replace(path)


DEFAULT_WEIGHTS={
    'expansion':1.0,'lineage_fidelity':1.0,'differentiated_function':1.2,
    'antigen_routing_score':1.2,'resilience':1.0,'manufacturing_fitness':0.8,
    'inflammatory_liability':1.1,'off_target_liability':1.1,'structure_score':0.45,
}
POSITIVE=['expansion','lineage_fidelity','differentiated_function','antigen_routing_score','resilience','manufacturing_fitness','structure_score']
NEGATIVE=['inflammatory_liability','off_target_liability']


class DesignCatalog:
    """Small cached catalog over immutable v0.x frozen candidate reports."""
    def __init__(self, root: Path):
        self.root=Path(root); self._cache={}; self.cache_hits=0; self.cache_misses=0
    def _load(self, rel: str):
        p=self.root/rel; stamp=(p.stat().st_mtime_ns,p.stat().st_size)
        c=self._cache.get(rel)
        if c and c[0]==stamp:
            self.cache_hits+=1; return c[1]
        self.cache_misses+=1
        obj=json.loads(p.read_text()); self._cache[rel]=(stamp,obj); return obj
    def therapeutics(self): return self._load('reports/generated_therapeutics_frozen.json')
    def car_fc(self): return self._load('reports/generated_car_fc_frozen.json')
    def car_gmp(self): return self._load('reports/generated_car_gmp_frozen.json')
    def clocks(self): return self._load('reports/generated_programs_frozen.json')


class IntegratedDesignStudio:
    def __init__(self, root, projects=None, jobs=None, genai=None):
        self.root=Path(root).resolve(); self.projects=projects; self.jobs=jobs; self.genai=genai
        self.sessions=self.root/'workspace/design_sessions'; self.sessions.mkdir(parents=True,exist_ok=True)
        self.frozen=self.root/'workspace/frozen_candidates'; self.frozen.mkdir(parents=True,exist_ok=True)
        self.reports=self.root/'workspace/reports'; self.reports.mkdir(parents=True,exist_ok=True)
        self.figures=self.root/'workspace/figures'; self.figures.mkdir(parents=True,exist_ok=True)
        self.ledger=self.root/'evidence/design_studio_ledger.jsonl'; self.ledger.parent.mkdir(parents=True,exist_ok=True)
        self.catalog=DesignCatalog(self.root)

    def _spath(self,sid): return self.sessions/f'{sid}.json'
    def get(self,sid):
        p=self._spath(sid)
        if not p.exists(): raise FileNotFoundError(sid)
        return json.loads(p.read_text())
    def list(self):
        out=[]
        for p in sorted(self.sessions.glob('DESIGN-*'),key=lambda x:x.stat().st_mtime,reverse=True):
            try: out.append(json.loads(p.read_text()))
            except Exception: pass
        return out
    def _save(self,s): s['updated_at']=now(); atomic_json(self._spath(s['session_id']),s); return s
    def _evidence(self, event, session_id, details):
        rec={'evidence_id':'EV-RC-'+uuid.uuid4().hex[:12], 'release':'1.1.0','record_type':'integrated_design_studio','event':event,'session_id':session_id,'created_at':now(),'details':details}
        with self.ledger.open('a') as f: f.write(json.dumps(rec,sort_keys=True)+'\n')
        return rec['evidence_id']

    def context(self):
        t=self.catalog.therapeutics(); c=self.catalog.car_fc(); g=self.catalog.car_gmp(); clocks=self.catalog.clocks()
        ref={}
        p=self.root/'reports/v1.0/reference/reference_status.json'
        if p.exists(): ref=json.loads(p.read_text())
        return {
          'dataset':{'dataset_id':'GSE150344','data_class':'REAL_PUBLIC_REFERENCE','longitudinal':False,'role':'GMP_STATE_REFERENCE'},
          'gmp_reference':ref,
          'car_fc_candidates':[{'car_fc_id':x['design']['car_fc_id'],'predicted':x.get('predicted',{}),'design':x['design']} for x in c.get('selected_candidates',[])],
          'car_gmp_candidates':[{'car_id':x['car']['car_id'],'predicted':x.get('predicted',{}),'structure_proxy':x.get('structure_proxy',{}),'design':x['car']} for x in g.get('selected_candidates',[])],
          'therapeutic_candidates':[{'therapy_id':x['design']['therapy_id'],'parent_car_fc_id':x['design']['parent_car_fc_id'],'metabolic_program_id':x['design']['metabolic_program_id'],'predicted':x.get('predicted',{}),'quality':x.get('quality',{})} for x in t.get('selected_whole_cell_candidates',[])],
          'clock_programs':[x.get('program',{}) for x in clocks.get('selected_programs',[])],
          'genai_runs':[{'run_id':r.get('run_id'),'model_id':r.get('model_id'),'task':r.get('task'),'status':(r.get('result') or {}).get('status'),'metrics':(r.get('result') or {}).get('metrics',{})} for r in (self.genai.runs_list() if self.genai is not None else []) if (r.get('result') or {}).get('status')=='COMPLETED'],
          'truthfulness':'GSE150344 provides a real cross-sectional GMP-state reference only. v0.x CAR/CAR-Fc/therapeutic catalogs and Virtual GMP values are synthetic software-validation artifacts, not biological efficacy claims.'
        }

    def create(self, project_id='gse150344-reference', name='Integrated therapeutic design session'):
        if self.projects is not None: self.projects.get(project_id)
        sid='DESIGN-'+uuid.uuid4().hex[:10]
        ctx=self.context(); carfc=ctx['car_fc_candidates'][0] if ctx['car_fc_candidates'] else {}
        s={
          'session_id':sid,'release':'1.1.0','name':name,'project_id':project_id,'created_at':now(),'updated_at':now(),
          'stage':'DATA_SELECTED','data_selection':ctx['dataset'],
          'gmp_state':{'state_label':'GMP','source':'GSE150344','reference_role':'real_state_reference','transfer_only':True},
          'conditioning':{'car_fc_id':carfc.get('car_fc_id'),'genai_model_id':None,'genai_run_id':None,'structure_source':'v0.6 deterministic proxy','objective_weights':DEFAULT_WEIGHTS.copy()},
          'evaluation':None,'selected_candidate_id':None,'frozen_candidate_ref':None,'experiment_freeze_ref':None,'report_ref':None,'figure_bundle_ref':None,
          'evidence_ids':[],
          'truthfulness':{'real_data_anchor':'GSE150344','longitudinal_model_used':False,'baker_neural_inference_required_for_session':False,'biological_validation':False}
        }
        ev=self._evidence('SESSION_CREATED',sid,{'project_id':project_id,'dataset_id':'GSE150344'}); s['evidence_ids'].append(ev)
        return self._save(s)

    def configure(self,sid,patch):
        s=self.get(sid); c=s['conditioning']
        for k in ('car_fc_id','genai_model_id','genai_run_id','structure_source'):
            if k in patch: c[k]=patch[k]
        if 'objective_weights' in patch:
            w=DEFAULT_WEIGHTS.copy(); w.update({k:float(v) for k,v in patch['objective_weights'].items() if k in w}); c['objective_weights']=w
        s['stage']='CONFIGURED'; ev=self._evidence('SESSION_CONFIGURED',sid,{'conditioning':c}); s['evidence_ids'].append(ev)
        return self._save(s)

    def _structure_score(self,item, session):
        q=item.get('quality',{})
        base=float(q.get('protein_interface_score',0.70) or 0.70)
        genai_id=session['conditioning'].get('genai_run_id')
        if genai_id and self.genai is not None:
            for r in self.genai.runs_list():
                if r['run_id']==genai_id:
                    m=(r.get('result') or {}).get('metrics') or {}
                    vals=[v for k,v in m.items() if isinstance(v,(int,float)) and any(t in k.lower() for t in ['conf','score','plddt','prmsd'])]
                    if vals:
                        x=float(np.mean(vals));
                        if x>1.0: x=x/100.0
                        base=max(0.0,min(1.0,x))
                    return base,'BAKER_GENAI_RESULT'
        return base,'V0X_STRUCTURE_OR_PROPERTY_PROXY'

    @staticmethod
    def _dominates(a,b):
        ge=all(a[k]>=b[k]-1e-12 for k in POSITIVE) and all(a[k]<=b[k]+1e-12 for k in NEGATIVE)
        strict=any(a[k]>b[k]+1e-12 for k in POSITIVE) or any(a[k]<b[k]-1e-12 for k in NEGATIVE)
        return ge and strict

    def evaluate(self,sid):
        t0=time.perf_counter(); s=self.get(sid); data=self.catalog.therapeutics().get('selected_whole_cell_candidates',[])
        rows=[]; w=s['conditioning']['objective_weights']; selected_carfc=s['conditioning'].get('car_fc_id')
        for item in data:
            d=item['design']; p=dict(item.get('predicted',{})); q=item.get('quality',{})
            ss,ssource=self._structure_score(item,s)
            row={'candidate_id':d['therapy_id'],'therapy_id':d['therapy_id'],'parent_car_fc_id':d['parent_car_fc_id'],'metabolic_program_id':d['metabolic_program_id'],'components':d.get('components',[]),'structure_score':ss,'structure_source':ssource,'quality':q}
            for k in POSITIVE[:-1]+NEGATIVE: row[k]=float(p.get(k,0.0) or 0.0)
            row['therapeutic_state_score']=float(p.get('therapeutic_state_score',0.0) or 0.0)
            row['car_fc_match']=bool(not selected_carfc or d['parent_car_fc_id']==selected_carfc)
            pos_den=sum(w[k] for k in POSITIVE); neg_den=sum(w[k] for k in NEGATIVE)
            benefit=sum(w[k]*row[k] for k in POSITIVE)/max(pos_den,1e-12)
            liability=sum(w[k]*row[k] for k in NEGATIVE)/max(neg_den,1e-12)
            reward=0.82*benefit+0.18*(1.0-liability)
            if selected_carfc and not row['car_fc_match']: reward-=0.025
            row['benefit_index']=float(benefit); row['liability_index']=float(liability); row['whole_cell_reward']=float(max(0.0,min(1.0,reward))); rows.append(row)
        # Pareto front uses a compact interpretable set of objectives to avoid high-dimensional all-frontier artifacts.
        def core_dom(a,b):
            apos=(a['therapeutic_state_score'],a['structure_score'],a['manufacturing_fitness']); bpos=(b['therapeutic_state_score'],b['structure_score'],b['manufacturing_fitness'])
            ar=a['liability_index']; br=b['liability_index']
            return all(x>=y-1e-12 for x,y in zip(apos,bpos)) and ar<=br+1e-12 and (any(x>y+1e-12 for x,y in zip(apos,bpos)) or ar<br-1e-12)
        seen={}
        for i,a in enumerate(rows):
            sig=tuple(round(a[k],9) for k in ('therapeutic_state_score','structure_score','manufacturing_fitness','liability_index'))
            a['pareto_equivalent_to']=seen.get(sig)
            if sig not in seen: seen[sig]=a['candidate_id']
            a['pareto_optimal']=a['pareto_equivalent_to'] is None and not any(core_dom(b,a) for j,b in enumerate(rows) if i!=j)
        rows.sort(key=lambda x:(x['pareto_optimal'],x['whole_cell_reward']),reverse=True)
        for rank,r in enumerate(rows,1): r['rank']=rank
        elapsed=(time.perf_counter()-t0)*1000
        s['evaluation']={'evaluated_at':now(),'candidate_count':len(rows),'pareto_count':sum(r['pareto_optimal'] for r in rows),'candidates':rows,'performance_ms':elapsed,'objective_definition':{'positive':POSITIVE,'liabilities':NEGATIVE,'weights':w},'truthfulness':'Whole-cell rewards use existing synthetic CausaMyelo v0.x predictions; GSE150344 contributes state-reference context, not treatment efficacy measurements.'}
        s['selected_candidate_id']=rows[0]['candidate_id'] if rows else None; s['stage']='PARETO_EVALUATED'
        ev=self._evidence('PARETO_EVALUATED',sid,{'candidate_count':len(rows),'pareto_count':s['evaluation']['pareto_count'],'performance_ms':elapsed}); s['evidence_ids'].append(ev)
        return self._save(s)

    def select(self,sid,candidate_id):
        s=self.get(sid)
        if not s.get('evaluation'): raise ValueError('Evaluate candidate pool first')
        ids={x['candidate_id'] for x in s['evaluation']['candidates']}
        if candidate_id not in ids: raise ValueError('Candidate not found in evaluated pool')
        s['selected_candidate_id']=candidate_id; s['stage']='CANDIDATE_SELECTED'; s['evidence_ids'].append(self._evidence('CANDIDATE_SELECTED',sid,{'candidate_id':candidate_id})); return self._save(s)

    def _lookup_carfc(self,carfc_id):
        for x in self.catalog.car_fc().get('selected_candidates',[]):
            if x['design']['car_fc_id']==carfc_id:return x
        return None
    def _lookup_therapy(self,therapy_id):
        for x in self.catalog.therapeutics().get('selected_whole_cell_candidates',[]):
            if x['design']['therapy_id']==therapy_id:return x
        raise KeyError(therapy_id)

    def freeze(self,sid):
        s=self.get(sid)
        cid=s.get('selected_candidate_id')
        if not cid: raise ValueError('Select a candidate first')
        item=self._lookup_therapy(cid); d=item['design']; p=item.get('predicted',{}); q=item.get('quality',{}); carfc=self._lookup_carfc(d['parent_car_fc_id'])
        components=[]
        for c in d.get('components',[]):
            components.append({k:c.get(k) for k in ['component_id','modality','variant_id','target_axis','direction','strength','start_h','duration_h','schedule_type','period_h','pulse_width_h','phase_h']})
        generated={
          'therapy_id':d['therapy_id'],'status':'frozen','parent_car_fc_id':d['parent_car_fc_id'],'metabolic_program_id':d['metabolic_program_id'],'components':components,
          'quality':{'aggregate_property_score':q.get('aggregate_property_score'),'aggregate_manufacturability':q.get('aggregate_manufacturability'),'synthesizability_score':q.get('synthesizability_score'),'protein_manufacturability_score':q.get('protein_manufacturability_score'),'regulatory_manufacturability_score':q.get('regulatory_manufacturability_score'),'schedule_feasibility_score':q.get('schedule_feasibility_score'),'filter_passed':q.get('filter_passed'),'biological_molecular_prediction':False},
          'selection_objective':'whole_cell_state','predicted_cell_state':p,'design_ref':'reports/generated_therapeutics_frozen.json','evidence_ids':list(s['evidence_ids'])
        }
        rec={'candidate_id':f'RC-{cid}','name':f'Integrated stable candidate {cid}','development_status':'generated','gmp_state':{'source_type':'GSE150344 real public reference','state_label':'GMP'},'gmp_reference':{'accession':'GSE150344','reference_role':'real_state_reference','state_transfer_only':True,'longitudinal':False},'generated_therapeutic_candidates':[generated],'evidence_ids':list(s['evidence_ids']),'tags':['v1.1.0','integrated-design-studio','GSE150344','whole-cell-objective'], 'integrated_design':{'session_id':sid,'stage':'CANDIDATE_FROZEN','dataset_id':'GSE150344','selected_candidate_id':cid,'pareto_rank':next((x['rank'] for x in s['evaluation']['candidates'] if x['candidate_id']==cid),None),'whole_cell_reward':next((x['whole_cell_reward'] for x in s['evaluation']['candidates'] if x['candidate_id']==cid),None),'structure_score':next((x['structure_score'] for x in s['evaluation']['candidates'] if x['candidate_id']==cid),None),'structure_source':next((x['structure_source'] for x in s['evaluation']['candidates'] if x['candidate_id']==cid),None),'evidence_ids':list(s['evidence_ids'])}}
        if carfc:
            cd=carfc['design']; cp=carfc.get('predicted',{})
            rec['car']={'status':'generated','binder':{'id':cd['car'].get('binder')},'hinge':{'id':cd['car'].get('hinge')},'transmembrane':{'id':cd['car'].get('transmembrane')},'signaling':[{'id':cd['car'].get('signaling')}], 'expression_control':{'promoter':cd['car'].get('promoter'),'scale':cd['car'].get('expression_scale')}}
            rec['car_fc']={'status':'generated','fc_subclass':cd.get('fc_architecture'),'fc_receptor_profile':{'predicted_antigen_routing_score':float(cp.get('antigen_routing_score',0.0))},'linker_geometry':{'id':cd.get('fc_linker')},'glyco_state':{'id':cd.get('glyco_state')}}
        # Carry a completed Baker run when one was explicitly selected.
        gid=s['conditioning'].get('genai_run_id')
        if gid and self.genai:
            for r in self.genai.runs_list():
                if r['run_id']==gid and r.get('result'):
                    rr=r['result']; rec['genai_runs']=[{'run_id':gid,'model_id':r.get('model_id') or 'unknown','task':r.get('task') or 'design','status':'completed','execution_profile':rr.get('execution_profile'),'artifacts':rr.get('artifacts',[]),'metrics':rr.get('metrics',{}),'evidence_ids':rr.get('evidence_ids',[]),'truthfulness':rr.get('truthfulness')}]
                    break
        ev=self._evidence('CANDIDATE_FROZEN',sid,{'candidate_id':cid,'candidate_ref':f'workspace/frozen_candidates/{sid}_{cid}.therapeutic_candidate.json','freeze_semantics':'computational handoff; hash is carried by session provenance and experiment freeze'}); s['evidence_ids'].append(ev)
        rec['evidence_ids']=list(s['evidence_ids']); rec['integrated_design']['evidence_ids']=list(s['evidence_ids'])
        if rec.get('generated_therapeutic_candidates'): rec['generated_therapeutic_candidates'][0]['evidence_ids']=list(s['evidence_ids'])
        validated=TherapeuticCandidate.model_validate(rec).model_dump(mode='json')
        payload=json.dumps(validated,indent=2,sort_keys=True).encode(); freeze_sha=sha256_bytes(payload)
        out=self.frozen/f'{sid}_{cid}.therapeutic_candidate.json'; out.write_bytes(payload)
        experiment={
          'release':'1.1.0','session_id':sid,'candidate_id':validated['candidate_id'],'candidate_ref':str(out.relative_to(self.root)),'candidate_sha256':freeze_sha,
          'frozen_at':now(),'model_or_catalog_refs':['reports/generated_therapeutics_frozen.json','reports/generated_car_fc_frozen.json'],'gmp_reference':'GSE150344',
          'experiment_status':'COMPUTATIONAL_CANDIDATE_FREEZE_ONLY','wetlab_executed':False,'prospective_validation':False,
          'truthfulness':'This freeze is a computational experiment-candidate handoff. It is not a prospective biological experiment or validation.'
        }
        exp_path=self.frozen/f'{sid}_{cid}.experiment_freeze.json'; atomic_json(exp_path,experiment)
        s['frozen_candidate_ref']=str(out.relative_to(self.root)); s['experiment_freeze_ref']=str(exp_path.relative_to(self.root)); s['candidate_freeze_sha256']=freeze_sha; s['stage']='CANDIDATE_FROZEN'
        return self._save(s)

    def evidence(self,sid=None):
        out=[]
        if self.ledger.exists():
            for line in self.ledger.read_text().splitlines():
                try:
                    r=json.loads(line)
                    if sid is None or r.get('session_id')==sid: out.append(r)
                except Exception: pass
        if self.genai is not None:
            for r in self.genai.ledger.list():
                if sid is None: out.append(r)
        return out

    def provenance(self,sid):
        s=self.get(sid)
        files={}
        for key in ['frozen_candidate_ref','experiment_freeze_ref','report_ref']:
            rel=s.get(key)
            if rel and (self.root/rel).exists(): files[key]={'path':rel,'sha256':sha256_file(self.root/rel),'bytes':(self.root/rel).stat().st_size}
        return {'session_id':sid,'release':'1.1.0','project_id':s['project_id'],'created_at':s['created_at'],'updated_at':s['updated_at'],'stage':s['stage'],'source_catalogs':{'therapeutics':'reports/generated_therapeutics_frozen.json','car_fc':'reports/generated_car_fc_frozen.json','gmp_reference':'GSE150344'},'conditioning':s['conditioning'],'evidence_ids':s['evidence_ids'],'artifacts':files,'truthfulness':s['truthfulness']}

    def performance(self):
        t=time.perf_counter(); self.context(); ctx_ms=(time.perf_counter()-t)*1000
        return {'release':'1.1.0','catalog_cache':{'hits':self.catalog.cache_hits,'misses':self.catalog.cache_misses},'context_build_ms':ctx_ms,'optimization':['immutable catalog cache','single-pass weighted reward','small-catalog Pareto audit','atomic JSON persistence'],'claim':'Performance diagnostics describe application execution only, not biological model performance.'}
