from __future__ import annotations
from pathlib import Path
from ..base import BackendReadiness, GenAIAdapter, CommandPlan, GenAIResult
from ..adapters_common import collect_artifacts
class CARFDiffusionAdapter(GenAIAdapter):
 model_id='CA_RFDiffusion'; task_label='motif-conditioned CA-trace protein backbone generation + refinement'
 def readiness(self):
  s=self.envm.backend_state(self.model_id); return BackendReadiness(self.model_id,True,s['source_ready'],s['checkpoint_ready'],s['environment_ready'],s['execution_profiles'],s['status'],s['source_path'],s['checkpoint_paths'],s['missing'],{'upstream_commit':s['upstream_commit'],'requires_submodules':True,'two_stage':True})
 def plan(self,request,run_dir):
  s=self.envm.backend_state(self.model_id); src=Path(s['source_path']) if s['source_path'] else None
  if not src:raise RuntimeError('CA RFdiffusion source is not installed')
  cps={Path(x).name:x for x in s['checkpoint_paths']}; ck=cps.get('ca_rfd_diffusion.pt')
  if not ck:raise RuntimeError('ca_rfd_diffusion.pt not provisioned')
  inp=Path(request.input_path or '').expanduser().resolve(); p=request.parameters; out=run_dir/'outputs';out.mkdir(parents=True,exist_ok=True)
  argv=['python',str(src/'rf_diffusion/run_inference.py'),'--config-name','RFdiffusion_CA_inference',f'inference.output_prefix={out}/sample',f'inference.ckpt_path={ck}',f'inference.input_pdb={inp}',f'inference.num_designs={int(p.get("num_designs",1))}',f'contigmap.contigs=[{p.get("contigs","150-150")}]',f'inference.ij_visible={p.get("ij_visible","a")}',f'inference.recenter_xt=true',f'motif_only_2d=true',f'diffuser.r3.noise_scale={float(p.get("noise_scale",0.05))}']
  if p.get('ligand'):argv.append(f'inference.ligand={p["ligand"]}')
  return CommandPlan(self.model_id,request.execution_profile,str(src/'rf_diffusion'),argv,output_dir=str(out),expected_outputs=['*.pdb','*.trb'],notes=['Diffusion stage only in beta adapter; refinement can be submitted as a follow-up stage.'])
 def parse_outputs(self,request,run_id,run_dir,plan): return GenAIResult(run_id,self.model_id,request.task,'COMPLETED',collect_artifacts(run_dir),{},upstream_command=plan.display,execution_profile=plan.profile,truthfulness='Generated backbone coordinates are computational designs; sequence design and independent structure validation remain separate stages.')
