from __future__ import annotations
from pathlib import Path
import hashlib, json, os, platform, shutil, subprocess, sys, zipfile
from .base import sha256_file

MODEL_DIRS={
 'NA-MPNN':'NA-MPNN-main','PLACER':'PLACER-main','CA_RFDiffusion':'CA_RFDiffusion-main',
 'RFdiffusion_All_Atom':'rf_diffusion_all_atom-main','RoseTTAFold_All_Atom':'RoseTTAFold-All-Atom-main'
}
ENV_NAMES={'NA-MPNN':'NA-MPNN','PLACER':'placer','CA_RFDiffusion':'ca_rfd','RFdiffusion_All_Atom':'rfdaa','RoseTTAFold_All_Atom':'rfaa'}

def env_name(model_id):
    if model_id=='PLACER' and platform.system()!='Darwin': return 'placer_env'
    return ENV_NAMES[model_id]
REQUIRED_IMPORTS={
 'NA-MPNN':['torch','numpy','prody'],
 'PLACER':['torch','numpy','pandas','openbabel','dgl','e3nn'],
}

class EnvironmentManager:
    def __init__(self, root: str|Path):
        self.root=Path(root).resolve(); self.workspace=self.root/'workspace/genai'
        self.sources=self.workspace/'sources'; self.checkpoints=self.workspace/'checkpoints'; self.sources.mkdir(parents=True,exist_ok=True); self.checkpoints.mkdir(parents=True,exist_ok=True)
        self.manifest=json.loads((self.root/'manifests/genai/baker_package_manifest.json').read_text())
        self.package_by_id={p['model_id']:p for p in self.manifest['packages']}
        self.config_path=self.workspace/'environment_config.json'
        if not self.config_path.exists(): self.config_path.write_text(json.dumps({'version':'1.1.0','backends':{}},indent=2))

    def config(self):
        try:return json.loads(self.config_path.read_text())
        except Exception:return {'version':'1.1.0','backends':{}}
    def save_config(self,cfg): self.config_path.write_text(json.dumps(cfg,indent=2,sort_keys=True))

    def candidate_archive_dirs(self):
        return [self.root/'third_party/packages',self.root.parent,Path.home()/'Downloads',Path.cwd(),Path('/mnt/data')]

    def discover_archives(self):
        out=[]
        seen=set()
        for p in self.manifest['packages']:
            for d in self.candidate_archive_dirs():
                for n in p.get('archive_names',[]):
                    f=d/n
                    if f.exists() and str(f.resolve()) not in seen:
                        seen.add(str(f.resolve())); out.append({'model_id':p['model_id'],'path':str(f.resolve()),'size_bytes':f.stat().st_size,'sha256':sha256_file(f),'known_archive':sha256_file(f)==p.get('known_archive_sha256')})
        return out

    @staticmethod
    def _safe_extract(zf:zipfile.ZipFile,dest:Path):
        dest=dest.resolve()
        for m in zf.infolist():
            target=(dest/m.filename).resolve()
            if dest not in target.parents and target!=dest: raise ValueError('Unsafe ZIP path')
        zf.extractall(dest)

    def install_archive(self, model_id:str, archive_path:str):
        p=self.package_by_id[model_id]; a=Path(archive_path).expanduser().resolve()
        if not a.exists(): raise FileNotFoundError(a)
        sha=sha256_file(a); install=self.sources/model_id
        if install.exists(): shutil.rmtree(install)
        install.mkdir(parents=True)
        with zipfile.ZipFile(a) as zf: self._safe_extract(zf,install)
        expected=MODEL_DIRS[model_id]
        candidates=[x for x in install.iterdir() if x.is_dir()]
        source=install/expected
        if not source.exists() and len(candidates)==1: source=candidates[0]
        if not source.exists(): raise RuntimeError(f'Cannot locate extracted source root for {model_id}')
        cfg=self.config(); b=cfg.setdefault('backends',{}).setdefault(model_id,{})
        b.update({'source_path':str(source),'archive_sha256':sha,'archive_path':str(a),'known_archive':sha==p.get('known_archive_sha256'),'upstream_commit':p.get('upstream_commit')})
        self.save_config(cfg)
        return self.backend_state(model_id)

    def source_path(self,model_id):
        cfg=self.config().get('backends',{}).get(model_id,{})
        p=Path(cfg.get('source_path','')).expanduser() if cfg.get('source_path') else None
        if p and p.exists(): return p.resolve()
        base=self.sources/model_id
        if base.exists():
            exp=base/MODEL_DIRS[model_id]
            if exp.exists(): return exp.resolve()
            dirs=[x for x in base.iterdir() if x.is_dir()]
            if len(dirs)==1:return dirs[0].resolve()
        return None

    def set_source_path(self,model_id,path):
        p=Path(path).expanduser().resolve();
        if not p.exists(): raise FileNotFoundError(p)
        cfg=self.config(); cfg.setdefault('backends',{}).setdefault(model_id,{})['source_path']=str(p); self.save_config(cfg); return self.backend_state(model_id)

    def conda_executable(self): return shutil.which('conda') or shutil.which('mamba') or shutil.which('micromamba')
    def tool_state(self):
        return {'conda':self.conda_executable(),'docker':shutil.which('docker'),'apptainer':shutil.which('apptainer') or shutil.which('singularity'),'slurm_sbatch':shutil.which('sbatch'),'python':sys.executable,'platform':platform.platform(),'machine':platform.machine()}

    def _conda_env_exists(self,name):
        exe=self.conda_executable()
        if not exe:return False
        try:
            r=subprocess.run([exe,'env','list','--json'],capture_output=True,text=True,timeout=15)
            if r.returncode:return False
            envs=json.loads(r.stdout).get('envs',[])
            return any(Path(e).name==name for e in envs)
        except Exception:return False

    def _imports_ready(self,model_id,python_exe=None,conda_env=None):
        mods=REQUIRED_IMPORTS.get(model_id,[])
        if not mods:return None,[]
        if not conda_env and (python_exe is None or Path(python_exe).resolve()==Path(sys.executable).resolve()):
            import importlib.util
            missing=[m for m in mods if importlib.util.find_spec(m) is None]
            return (not missing),missing
        code=';'.join([f'import {m}' for m in mods])
        try:
            if conda_env and self.conda_executable():cmd=[self.conda_executable(),'run','-n',conda_env,'python','-c',code]
            else:cmd=[python_exe or sys.executable,'-c',code]
            r=subprocess.run(cmd,capture_output=True,text=True,timeout=45)
            return r.returncode==0,([] if r.returncode==0 else mods)
        except Exception:return False,mods

    def checkpoint_paths(self,model_id,source=None):
        p=self.package_by_id[model_id]; source=source or self.source_path(model_id); out=[]
        cfg=self.config().get('backends',{}).get(model_id,{})
        for x in cfg.get('checkpoint_paths',[]):
            q=Path(x).expanduser()
            if q.exists():out.append(str(q.resolve()))
        for rel in p.get('bundled_checkpoints',[]):
            if source and (source/rel).exists() and str((source/rel).resolve()) not in out:out.append(str((source/rel).resolve()))
        for name in p.get('external_checkpoints',[]):
            candidates=[self.checkpoints/model_id/name,self.root/'third_party/checkpoints'/model_id/name]
            for c in candidates:
                if c.exists() and str(c.resolve()) not in out:out.append(str(c.resolve()));break
        return out

    def register_checkpoint(self,model_id,path):
        p=Path(path).expanduser().resolve()
        if not p.exists():raise FileNotFoundError(p)
        cfg=self.config(); b=cfg.setdefault('backends',{}).setdefault(model_id,{})
        arr=b.setdefault('checkpoint_paths',[])
        if str(p) not in arr:arr.append(str(p))
        self.save_config(cfg);return self.backend_state(model_id)

    def set_container_image(self,model_id,path):
        p=Path(path).expanduser().resolve()
        if not p.exists():raise FileNotFoundError(p)
        cfg=self.config();cfg.setdefault('backends',{}).setdefault(model_id,{})['container_image']=str(p);self.save_config(cfg);return self.backend_state(model_id)

    def set_database_root(self,model_id,path):
        p=Path(path).expanduser().resolve()
        if not p.exists():raise FileNotFoundError(p)
        cfg=self.config();cfg.setdefault('backends',{}).setdefault(model_id,{})['database_root']=str(p);self.save_config(cfg);return self.backend_state(model_id)

    def backend_state(self,model_id):
        p=self.package_by_id[model_id]; source=self.source_path(model_id); cps=self.checkpoint_paths(model_id,source)
        tools=self.tool_state(); envname=env_name(model_id); conda_ok=self._conda_env_exists(envname)
        current_ok,missing_imports=self._imports_ready(model_id)
        conda_imports=None; conda_missing=[]
        if conda_ok and model_id in REQUIRED_IMPORTS: conda_imports,conda_missing=self._imports_ready(model_id,conda_env=envname)
        source_ready=bool(source)
        expected_cp=len(p.get('bundled_checkpoints',[])+p.get('external_checkpoints',[]))
        cp_ready=(len(cps)>=expected_cp) if expected_cp else True
        profiles=[]
        if source_ready:
            if current_ok:profiles.append('local_current')
            if conda_ok and (conda_imports is not False):profiles.append('conda')
            if tools['docker']:profiles.append('docker')
            if tools['apptainer']:profiles.append('apptainer')
            if tools['slurm_sbatch']:profiles.append('slurm')
        # For heavy adapters, environment readiness means an execution substrate exists; deeper model deps are reported separately.
        if model_id in ('NA-MPNN','PLACER'): env_ready=bool(current_ok or (conda_ok and conda_imports))
        elif model_id=='RFdiffusion_All_Atom': env_ready=bool(tools['apptainer'])
        elif model_id=='RoseTTAFold_All_Atom': env_ready=bool(conda_ok or tools['docker'])
        else: env_ready=bool(conda_ok)
        missing=[]
        if not source_ready:missing.append('source package')
        if not cp_ready:missing.append('checkpoint(s)')
        if not env_ready:missing.append('runtime environment')
        if missing_imports and not conda_ok:missing.append('python modules: '+','.join(missing_imports))
        status='READY' if source_ready and cp_ready and env_ready else ('SOURCE_READY_ENV_NEEDED' if source_ready and cp_ready else 'NOT_READY')
        return {'model_id':model_id,'source_ready':source_ready,'source_path':str(source) if source else None,'checkpoint_ready':cp_ready,'checkpoint_paths':cps,'environment_ready':env_ready,'execution_profiles':profiles,'status':status,'missing':missing,'conda_env':envname,'conda_env_exists':conda_ok,'current_python_imports_ready':current_ok,'known_archive':self.config().get('backends',{}).get(model_id,{}).get('known_archive',False),'upstream_commit':p.get('upstream_commit'),'tools':tools,'container_image':self.config().get('backends',{}).get(model_id,{}).get('container_image'),'database_root':self.config().get('backends',{}).get(model_id,{}).get('database_root')}

    def all_states(self): return [self.backend_state(p['model_id']) for p in self.manifest['packages']]

    def setup_instructions(self,model_id):
        src=self.source_path(model_id); env=env_name(model_id)
        if model_id=='NA-MPNN':
            cmds=[f'conda create -n {env} -y python=3.12',f'conda install -n {env} -c pytorch -c nvidia -c conda-forge openbabel ProDy pyarrow pandas pytorch cmake -y']
        elif model_id=='PLACER':
            if src:
                yml='envs/placer_env_mac.yml' if platform.system()=='Darwin' else 'envs/placer_env.yml'
                cmds=[f'conda env create -f "{src/yml}"']
            else:cmds=['Install the PLACER source package first.']
        elif model_id=='CA_RFDiffusion': cmds=[f'cd "{src}" && ./make_conda.sh' if src else 'Install CA RFdiffusion source first.','Provision ca_rfd_diffusion.pt and ca_rfd_refinement.pt.','Initialize required git submodules if using an upstream checkout.']
        elif model_id=='RFdiffusion_All_Atom':cmds=['Install Apptainer.','Provision rf_se3_diffusion.sif.','Provision RFDiffusionAA_paper_weights.pt.']
        else:cmds=['Create the RFAA environment or Docker image.','Provision RFAA_paper_weights.pt.','Provision UniRef30, BFD and pdb100 databases and configure paths.']
        return {'model_id':model_id,'commands':cmds,'note':'Environment setup may require internet access and is never performed silently by CausaMyelo.'}
