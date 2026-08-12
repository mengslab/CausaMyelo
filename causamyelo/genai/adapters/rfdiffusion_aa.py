from __future__ import annotations
from pathlib import Path
from ..base import BackendReadiness, GenAIAdapter, CommandPlan, GenAIResult
from ..adapters_common import collect_artifacts
class RFDiffusionAAAdapter(GenAIAdapter):
 model_id='RFdiffusion_All_Atom'; task_label='all-atom small-molecule / motif-conditioned protein backbone generation'
 def readiness(self):
  s=self.envm.backend_state(self.model_id); configured=s.get('container_image'); fallback=self.root/'workspace/genai/checkpoints/RFdiffusion_All_Atom/rf_se3_diffusion.sif'; image=Path(configured).expanduser() if configured else fallback; image_ok=image.exists(); details={'upstream_commit':s['upstream_commit'],'container_image':str(image) if image_ok else None,'container_image_present':image_ok,'preferred_profile':'apptainer'}; ready=s['source_ready'] and s['checkpoint_ready'] and s['environment_ready'] and image_ok; status='READY' if ready else s['status']; missing=list(s['missing'])+([] if image_ok else ['rf_se3_diffusion.sif / configured Apptainer image']); return BackendReadiness(self.model_id,True,s['source_ready'],s['checkpoint_ready'],ready,s['execution_profiles'],status,s['source_path'],s['checkpoint_paths'],missing,details)
 def plan(self,request,run_dir):
  s=self.envm.backend_state(self.model_id);src=Path(s['source_path']) if s['source_path'] else None
  if not src:raise RuntimeError('RFdiffusionAA source is not installed')
  inp=Path(request.input_path or '').expanduser().resolve();p=request.parameters;out=run_dir/'outputs';out.mkdir(parents=True,exist_ok=True)
  argv=['python','-u',str(src/'run_inference.py'),'inference.deterministic=True',f'diffuser.T={int(p.get("T",100))}',f'inference.output_prefix={out}/sample',f'inference.input_pdb={inp}',f'contigmap.contigs=[\'{p.get("contigs","150-150")}\']',f'inference.num_designs={int(p.get("num_designs",1))}',f'inference.design_startnum={int(p.get("design_startnum",0))}']
  if p.get('ligand'):argv.append(f'inference.ligand={p["ligand"]}')
  return CommandPlan(self.model_id,request.execution_profile,str(src),argv,output_dir=str(out),expected_outputs=['sample_*.pdb','*_traj.pdb'])
 def parse_outputs(self,request,run_id,run_dir,plan):return GenAIResult(run_id,self.model_id,request.task,'COMPLETED',collect_artifacts(run_dir),{},upstream_command=plan.display,execution_profile=plan.profile,truthfulness='RFdiffusionAA outputs are generated structures; their sequences have no design meaning unless a separate sequence-design stage is applied.')
