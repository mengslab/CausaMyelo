from __future__ import annotations
from pathlib import Path
import json, os, shutil, subprocess, time
from .base import CommandPlan

class ExecutionError(RuntimeError): pass
class EnvironmentBlocked(ExecutionError): pass

class ExecutionEngine:
    def __init__(self, root): self.root=Path(root).resolve()

    def wrap(self, plan:CommandPlan, conda_env:str|None=None, container_image:str|None=None):
        if plan.profile=='local_current': return plan.argv
        if plan.profile=='conda':
            conda=shutil.which('conda') or shutil.which('mamba') or shutil.which('micromamba')
            if not conda:raise EnvironmentBlocked('Conda/Mamba is not available')
            if not conda_env:raise EnvironmentBlocked('No conda environment configured')
            return [conda,'run','-n',conda_env]+plan.argv
        if plan.profile=='apptainer':
            app=shutil.which('apptainer') or shutil.which('singularity')
            if not app:raise EnvironmentBlocked('Apptainer/Singularity is not available')
            if not container_image or not Path(container_image).exists():raise EnvironmentBlocked('Apptainer image is not configured')
            return [app,'exec','--nv',str(container_image)]+plan.argv
        if plan.profile=='docker':
            docker=shutil.which('docker')
            if not docker:raise EnvironmentBlocked('Docker is not available')
            if not container_image:raise EnvironmentBlocked('Docker image is not configured')
            cwd=Path(plan.cwd).resolve(); return [docker,'run','--rm','--gpus','all','-v',f'{cwd}:/workdir','-w','/workdir',container_image]+plan.argv
        if plan.profile=='slurm': return plan.argv
        raise EnvironmentBlocked(f'Unknown execution profile {plan.profile}')

    def run(self,plan:CommandPlan, log_path:Path, conda_env=None, container_image=None):
        log_path.parent.mkdir(parents=True,exist_ok=True)
        if plan.profile=='slurm': return self.submit_slurm(plan,log_path,conda_env=conda_env)
        argv=self.wrap(plan,conda_env=conda_env,container_image=container_image)
        env=os.environ.copy(); env.update(plan.env)
        t=time.time()
        with log_path.open('w') as log:
            log.write('$ '+' '.join(str(x) for x in argv)+'\n\n'); log.flush()
            p=subprocess.run(argv,cwd=plan.cwd,env=env,stdout=log,stderr=subprocess.STDOUT,text=True)
        if p.returncode: raise ExecutionError(f'Upstream process exited with code {p.returncode}; see {log_path}')
        return {'returncode':p.returncode,'elapsed_s':time.time()-t,'log_path':str(log_path)}

    def submit_slurm(self,plan:CommandPlan,log_path:Path,conda_env=None):
        sbatch=shutil.which('sbatch')
        if not sbatch:raise EnvironmentBlocked('sbatch is not available')
        script=log_path.with_suffix('.slurm.sh')
        lines=['#!/bin/bash','#SBATCH --job-name=causamyelo-genai','#SBATCH --gres=gpu:1','#SBATCH --cpus-per-task=4','#SBATCH --mem=16G',f'#SBATCH --output={log_path}']
        if conda_env:lines+=['source "$(conda info --base)/etc/profile.d/conda.sh"',f'conda activate {conda_env}']
        lines+=['cd '+subprocess.list2cmdline([plan.cwd]),subprocess.list2cmdline(plan.argv)]
        script.write_text('\n'.join(lines)+'\n'); script.chmod(0o755)
        r=subprocess.run([sbatch,str(script)],capture_output=True,text=True)
        if r.returncode:raise ExecutionError(r.stderr.strip() or 'sbatch failed')
        return {'submitted':True,'scheduler_output':r.stdout.strip(),'slurm_script':str(script),'log_path':str(log_path)}
