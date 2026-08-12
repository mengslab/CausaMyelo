from __future__ import annotations
from pathlib import Path
import sys
from ..base import BackendReadiness, GenAIAdapter, GenAIRequest, CommandPlan, GenAIResult
from ..adapters_common import collect_artifacts, fasta_sequences

class NAMPNNAdapter(GenAIAdapter):
    model_id='NA-MPNN'; task_label='structure-conditioned nucleic-acid sequence design / protein-DNA specificity'
    def readiness(self):
        s=self.envm.backend_state(self.model_id)
        return BackendReadiness(self.model_id,True,s['source_ready'],s['checkpoint_ready'],s['environment_ready'],s['execution_profiles'],s['status'],s['source_path'],s['checkpoint_paths'],s['missing'],{'upstream_commit':s['upstream_commit'],'known_archive':s['known_archive'],'conda_env':s['conda_env']})
    def plan(self,request,run_dir):
        s=self.envm.backend_state(self.model_id); source=Path(s['source_path']) if s['source_path'] else None
        if not source:raise RuntimeError('NA-MPNN source is not installed')
        inp=Path(request.input_path or source/'inference/examples/4oqu.pdb').expanduser().resolve()
        if not inp.exists():raise FileNotFoundError(inp)
        mode=request.task if request.task in ('design','specificity') else 'design'; out=run_dir/'outputs'; out.mkdir(parents=True,exist_ok=True)
        ck=source/('models/design_model/s_19137.pt' if mode=='design' else 'models/specificity_model/s_70114.pt')
        py='python' if request.execution_profile in ('conda','slurm') else sys.executable
        argv=[py,str(source/'inference/run.py'),'--model_type','na_mpnn','--mode',mode,'--checkpoint_na_mpnn',str(ck),'--pdb_path',str(inp),'--out_folder',str(out)]
        p=request.parameters
        if mode=='design':
            argv += ['--batch_size',str(int(p.get('batch_size',1))),'--number_of_batches',str(int(p.get('number_of_batches',1))),'--temperature',str(float(p.get('temperature',0.2))),'--seed',str(int(p.get('seed',42)))]
            if p.get('design_na_only',True):argv+=['--design_na_only','1']
            if p.get('omit_AA'):argv+=['--omit_AA',str(p['omit_AA'])]
        else:
            argv+=['--design_na_only','1','--output_pdbs','0','--output_sequences','0','--output_specificity','1','--omit_AA',str(p.get('omit_AA','ARNDCQEGHILKMFPSTWYVX')),'--batch_size',str(int(p.get('batch_size',30))),'--number_of_batches',str(int(p.get('number_of_batches',1))),'--seed',str(int(p.get('seed',42)))]
        return CommandPlan(self.model_id,request.execution_profile,str(source),argv,output_dir=str(out),expected_outputs=['seqs/*.fa','backbones/*.pdb'] if mode=='design' else ['specificity/*.npz'])
    def parse_outputs(self,request,run_id,run_dir,plan):
        seq=fasta_sequences(run_dir); arts=collect_artifacts(run_dir)
        return GenAIResult(run_id,self.model_id,request.task,'COMPLETED',arts,{'n_sequences':len(seq),'sequences':seq[:25]},upstream_command=plan.display,execution_profile=plan.profile,truthfulness='NA-MPNN output is a structure-conditioned nucleic-acid design/specificity prediction. It is not a general promoter/enhancer generator and is not biological validation.')
