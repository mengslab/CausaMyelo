from __future__ import annotations
from pathlib import Path
from ..base import BackendReadiness, GenAIAdapter, CommandPlan, GenAIResult
from ..adapters_common import collect_artifacts
class RFAAAdapter(GenAIAdapter):
 model_id='RoseTTAFold_All_Atom'; task_label='all-atom biomolecular complex structure prediction'
 def readiness(self):
  s=self.envm.backend_state(self.model_id); configured=s.get('database_root'); dbroot=Path(configured).expanduser() if configured else self.root/'workspace/genai/checkpoints/RoseTTAFold_All_Atom/databases'; required=['UniRef30_2020_06','bfd','pdb100_2021Mar03']; dbok=all((dbroot/x).exists() for x in required); ready=s['source_ready'] and s['checkpoint_ready'] and s['environment_ready'] and dbok; missing=list(s['missing'])+([] if dbok else ['RFAA sequence/template databases']); return BackendReadiness(self.model_id,True,s['source_ready'],s['checkpoint_ready'],ready,s['execution_profiles'],'READY' if ready else s['status'],s['source_path'],s['checkpoint_paths'],missing,{'upstream_commit':s['upstream_commit'],'databases_ready':dbok,'database_root':str(dbroot),'required_databases':required})
 def plan(self,request,run_dir):
  s=self.envm.backend_state(self.model_id);src=Path(s['source_path']) if s['source_path'] else None
  if not src:raise RuntimeError('RFAA source is not installed')
  inp=Path(request.input_path or '').expanduser().resolve();out=run_dir/'outputs';out.mkdir(parents=True,exist_ok=True);cfg=run_dir/'rfaa_job.yaml';job='causamyelo_'+run_dir.name
  cfg.write_text('defaults:\n  - base\n\njob_name: "'+job+'"\nprotein_inputs:\n  A:\n    fasta_file: "'+str(inp)+'"\n')
  argv=['python','-m','rf2aa.run_inference','-cd',str(run_dir),'--config-name',cfg.stem]
  return CommandPlan(self.model_id,request.execution_profile,str(src),argv,output_dir=str(out),expected_outputs=['*.pdb'])
 def parse_outputs(self,request,run_id,run_dir,plan):return GenAIResult(run_id,self.model_id,request.task,'COMPLETED',collect_artifacts(run_dir),{},upstream_command=plan.display,execution_profile=plan.profile,truthfulness='RFAA outputs are computational structure predictions with model confidence; they are not experimental structural validation.')
