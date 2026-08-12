from __future__ import annotations
from pathlib import Path
from datetime import datetime, timezone
import json, os, platform, shutil, sys, uuid, subprocess
from .base import GenAIRequest, sha256_file
from .environment import EnvironmentManager
from .execution import ExecutionEngine, EnvironmentBlocked, ExecutionError
from .evidence import GenAIEvidenceLedger
from .adapters import NAMPNNAdapter, PLACERAdapter, CARFDiffusionAdapter, RFDiffusionAAAdapter, RFAAAdapter
from causamyelo.schemas.candidate import TherapeuticCandidate


def now():return datetime.now(timezone.utc).isoformat()

class GenAIStudio:
    def __init__(self, root, job_manager):
        self.root=Path(root).resolve(); self.jobs=job_manager; self.envm=EnvironmentManager(self.root); self.engine=ExecutionEngine(self.root)
        self.runs=self.root/'workspace/genai/runs'; self.runs.mkdir(parents=True,exist_ok=True)
        self.ledger=GenAIEvidenceLedger(self.root/'evidence/genai_ledger.jsonl')
        self.adapters={a.model_id:a for a in [NAMPNNAdapter(self.root,self.envm),PLACERAdapter(self.root,self.envm),CARFDiffusionAdapter(self.root,self.envm),RFDiffusionAAAdapter(self.root,self.envm),RFAAAdapter(self.root,self.envm)]}

    def model_descriptors(self): return [self.adapters[k].descriptor() for k in ['NA-MPNN','PLACER','CA_RFDiffusion','RFdiffusion_All_Atom','RoseTTAFold_All_Atom']]
    def environment_report(self): return {'tools':self.envm.tool_state(),'backends':self.envm.all_states(),'discovered_archives':self.envm.discover_archives()}
    def setup_instructions(self,model_id): return self.envm.setup_instructions(model_id)
    def install_archive(self,model_id,path): return self.envm.install_archive(model_id,path)

    def choose_profile(self,model_id,requested):
        s=self.envm.backend_state(model_id); profiles=s['execution_profiles']
        if requested and requested!='auto':return requested
        if model_id=='RFdiffusion_All_Atom' and 'apptainer' in profiles:return 'apptainer'
        if 'conda' in profiles:return 'conda'
        if 'local_current' in profiles:return 'local_current'
        if 'slurm' in profiles:return 'slurm'
        if 'docker' in profiles:return 'docker'
        if 'apptainer' in profiles:return 'apptainer'
        return 'conda' if self.envm.conda_executable() else 'local_current'


    def setup_environment(self,model_id):
        info=self.envm.setup_instructions(model_id)
        if model_id not in ('NA-MPNN','PLACER'):
            raise EnvironmentBlocked('Automated environment creation is enabled only for NA-MPNN and PLACER in beta; use the displayed heavy-backend setup instructions for this model.')
        if not self.envm.conda_executable():
            raise EnvironmentBlocked('Conda/Mamba is not available on this machine. Install Miniconda/Miniforge first.')
        commands=info['commands']
        log=self.root/'workspace/genai/logs'/f'setup_{model_id.replace("/","_")}.log';log.parent.mkdir(parents=True,exist_ok=True)
        def work():
            with log.open('w') as fh:
                for cmd in commands:
                    fh.write('$ '+cmd+'\n');fh.flush()
                    r=subprocess.run(cmd,shell=True,cwd=self.envm.source_path(model_id) or self.root,stdout=fh,stderr=subprocess.STDOUT,text=True)
                    if r.returncode:raise ExecutionError(f'Environment setup command failed ({r.returncode}); see {log}')
            return {'model_id':model_id,'environment':self.envm.backend_state(model_id),'log_path':str(log.relative_to(self.root))}
        return self.jobs.submit('genai_environment_setup:'+model_id,work,{'model_id':model_id,'commands':commands})

    def preview(self,request_dict):
        req=GenAIRequest(**request_dict); req.execution_profile=self.choose_profile(req.model_id,req.execution_profile)
        run_dir=self.runs/'PREVIEW'; run_dir.mkdir(exist_ok=True)
        plan=self.adapters[req.model_id].plan(req,run_dir)
        return {'request':req.__dict__,'readiness':self.adapters[req.model_id].descriptor(),'plan':{'profile':plan.profile,'cwd':plan.cwd,'argv':plan.argv,'display':plan.display,'expected_outputs':plan.expected_outputs,'notes':plan.notes}}

    def submit(self,request_dict):
        req=GenAIRequest(**request_dict); req.execution_profile=self.choose_profile(req.model_id,req.execution_profile)
        adapter=self.adapters.get(req.model_id)
        if not adapter:raise KeyError(req.model_id)
        run_id='GENAI-'+uuid.uuid4().hex[:12]; run_dir=self.runs/run_id;run_dir.mkdir(parents=True)
        (run_dir/'request.json').write_text(json.dumps(req.__dict__,indent=2,sort_keys=True))
        readiness=adapter.descriptor(); (run_dir/'readiness_at_submit.json').write_text(json.dumps(readiness,indent=2,sort_keys=True))

        def work():
            fresh=adapter.readiness()
            if not fresh.source_ready:raise EnvironmentBlocked(f'{req.model_id}: source package is not installed. Use Model Center → Discover/install source.')
            if not fresh.checkpoint_ready:raise EnvironmentBlocked(f'{req.model_id}: required checkpoint(s) are not provisioned.')
            if not fresh.environment_ready:raise EnvironmentBlocked(f'{req.model_id}: runtime environment is not ready. Use Environment Manager setup instructions.')
            plan=adapter.plan(req,run_dir); (run_dir/'command_plan.json').write_text(json.dumps({'model_id':plan.model_id,'profile':plan.profile,'cwd':plan.cwd,'argv':plan.argv,'display':plan.display,'expected_outputs':plan.expected_outputs,'notes':plan.notes},indent=2))
            st=self.envm.backend_state(req.model_id)
            image=st.get('container_image')
            # RFdiffusionAA commonly uses an Apptainer SIF. Fall back to the conventional local path only when configured image is absent.
            if req.model_id=='RFdiffusion_All_Atom' and not image:
                fallback=self.root/'workspace/genai/checkpoints/RFdiffusion_All_Atom/rf_se3_diffusion.sif'
                image=str(fallback) if fallback.exists() else None
            execution=self.engine.run(plan,run_dir/'run.log',conda_env=st.get('conda_env'),container_image=image)
            result=adapter.parse_outputs(req,run_id,run_dir,plan)
            evidence_id=self.ledger.append({'run_id':run_id,'model_id':req.model_id,'task':req.task,'status':'COMPLETED','project_id':req.project_id,'execution_profile':req.execution_profile,'source_path':fresh.source_path,'checkpoint_paths':fresh.checkpoint_paths,'upstream_command':plan.display,'input_path':req.input_path,'input_sha256':sha256_file(req.input_path) if req.input_path and Path(req.input_path).exists() else None,'output_artifacts':[a.__dict__ for a in result.artifacts],'truthfulness':result.truthfulness})
            result.evidence_ids=[evidence_id]
            candidate=self._candidate_record(req,result,run_dir)
            result.candidate_ref=str((run_dir/'therapeutic_candidate.json').relative_to(self.root))
            (run_dir/'result.json').write_text(json.dumps({'run_id':result.run_id,'model_id':result.model_id,'task':result.task,'status':result.status,'artifacts':[a.__dict__ for a in result.artifacts],'metrics':result.metrics,'candidate_ref':result.candidate_ref,'evidence_ids':result.evidence_ids,'upstream_command':result.upstream_command,'execution_profile':result.execution_profile,'truthfulness':result.truthfulness,'execution':execution},indent=2,sort_keys=True))
            return {'run_id':run_id,'model_id':req.model_id,'status':'COMPLETED','candidate_ref':result.candidate_ref,'evidence_ids':result.evidence_ids,'artifacts':[a.__dict__ for a in result.artifacts],'metrics':result.metrics,'viewer_structure':self._first_structure_url(run_id,result)}
        return self.jobs.submit('genai:'+req.model_id,work,{'run_id':run_id,**req.__dict__})

    def _first_structure_url(self,run_id,result):
        for a in result.artifacts:
            if a.role=='structure':return f'/genai-files/{run_id}/{a.path}'
        return None

    def _candidate_record(self,req,result,run_dir):
        record={
          'candidate_id':req.candidate_id or f'GENAI-{req.model_id.replace("_", "-")}-{result.run_id[-8:]}',
          'name':f'{req.model_id} {req.task} output','development_status':'generated',
          'genai_runs':[{
             'run_id':result.run_id,'model_id':req.model_id,'task':req.task,'status':'completed','execution_profile':result.execution_profile,
             'input_ref':req.input_path,'artifacts':[{'artifact_id':a.artifact_id,'role':a.role,'path':a.path,'sha256':a.sha256,'media_type':a.media_type} for a in result.artifacts],
             'metrics':result.metrics,'evidence_ids':result.evidence_ids,'truthfulness':result.truthfulness
          }],
          'evidence_ids':result.evidence_ids,'tags':['genai',req.model_id,req.task]
        }
        # Validate through the same stable TherapeuticCandidate schema used by all CausaMyelo layers.
        validated=TherapeuticCandidate.model_validate(record)
        payload=validated.model_dump(mode='json')
        (run_dir/'therapeutic_candidate.json').write_text(json.dumps(payload,indent=2,sort_keys=True))
        return payload

    def runs_list(self):
        out=[]
        for d in sorted(self.runs.glob('GENAI-*'),key=lambda x:x.stat().st_mtime,reverse=True):
            req={};res={}
            try:req=json.loads((d/'request.json').read_text())
            except Exception:pass
            try:res=json.loads((d/'result.json').read_text())
            except Exception:pass
            out.append({'run_id':d.name,'model_id':req.get('model_id'),'task':req.get('task'),'result':res,'files':[str(p.relative_to(d)) for p in d.rglob('*') if p.is_file()]})
        return out
