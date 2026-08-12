from __future__ import annotations
from pathlib import Path
import sys
from ..base import BackendReadiness, GenAIAdapter, CommandPlan, GenAIResult
from ..adapters_common import collect_artifacts, csv_summary

class PLACERAdapter(GenAIAdapter):
    model_id='PLACER'; task_label='protein-ligand atomistic conformational ensemble / local docking refinement'
    def readiness(self):
        s=self.envm.backend_state(self.model_id)
        return BackendReadiness(self.model_id,True,s['source_ready'],s['checkpoint_ready'],s['environment_ready'],s['execution_profiles'],s['status'],s['source_path'],s['checkpoint_paths'],s['missing'],{'upstream_commit':s['upstream_commit'],'known_archive':s['known_archive'],'conda_env':s['conda_env']})
    def plan(self,request,run_dir):
        s=self.envm.backend_state(self.model_id); source=Path(s['source_path']) if s['source_path'] else None
        if not source:raise RuntimeError('PLACER source is not installed')
        inp=Path(request.input_path or source/'examples/inputs/3rgk.pdb').expanduser().resolve()
        if not inp.exists():raise FileNotFoundError(inp)
        out=run_dir/'outputs'; out.mkdir(parents=True,exist_ok=True); p=request.parameters
        py='python' if request.execution_profile in ('conda','slurm') else sys.executable
        argv=[py,str(source/'run_PLACER.py'),'-f',str(inp),'-o',str(out),'-n',str(int(p.get('nsamples',5))),'--weights',str(source/'weights/PLACER_model_1.pt'),'--rerank',str(p.get('rerank','prmsd'))]
        for ligand in p.get('predict_ligand',[]) or []: argv+=['--predict_ligand',str(ligand)]
        if p.get('exclude_common_ligands',True):argv+=['--exclude_common_ligands']
        if p.get('target_res'):argv+=['--target_res',str(p['target_res'])]
        return CommandPlan(self.model_id,request.execution_profile,str(source),argv,output_dir=str(out),expected_outputs=['*.pdb','*.csv'])
    def parse_outputs(self,request,run_id,run_dir,plan):
        arts=collect_artifacts(run_dir); pdbs=[a for a in arts if a.role=='structure']; scores=csv_summary(run_dir)
        return GenAIResult(run_id,self.model_id,request.task,'COMPLETED',arts,{'n_structure_files':len(pdbs),'score_tables':scores},upstream_command=plan.display,execution_profile=plan.profile,truthfulness='PLACER produces computational protein-ligand conformational ensembles/confidence scores; these are not measured binding affinities or therapeutic efficacy.')
