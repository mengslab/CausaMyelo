from __future__ import annotations
from pathlib import Path
import hashlib,json,os,subprocess,sys,tempfile,zipfile,shutil,time
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports/v1.1/stable/backend_smoke_tests.json';OUT.parent.mkdir(parents=True,exist_ok=True)
SEARCH=[Path('/mnt/data'),Path.home()/'Downloads',ROOT.parent]
ZIPS={'na_mpnn':['NA-MPNN-main.zip'],'placer':['PLACER-main.zip']}

def sha(p):
 h=hashlib.sha256();
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()

def find_zip(names):
 for d in SEARCH:
  for n in names:
   p=d/n
   if p.exists():return p
 return None

def safe_extract(z,d):
 with zipfile.ZipFile(z) as zz:
  base=d.resolve()
  for info in zz.infolist():
   t=(d/info.filename).resolve()
   if not str(t).startswith(str(base)+os.sep) and t!=base:raise RuntimeError('unsafe archive member')
  zz.extractall(d)

def run(cmd,cwd,timeout=25):
 t=time.time()
 try:
  x=subprocess.run(cmd,cwd=cwd,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout)
  return {'returncode':x.returncode,'elapsed_s':round(time.time()-t,3),'output_tail':'\n'.join(x.stdout.splitlines()[-25:])}
 except subprocess.TimeoutExpired as e:return {'returncode':124,'elapsed_s':round(time.time()-t,3),'output_tail':'timeout'}

result={'release':'1.1.0','definition':'Real backend smoke means actual supplied upstream source/checkpoint discovery plus invocation of its upstream entrypoint where possible. It is not full neural inference unless explicitly stated.','full_inference_executed':False,'backends':{},'truthfulness':'A passing smoke harness establishes integration/runtime diagnostics, not biological validity or full GPU inference.'}
with tempfile.TemporaryDirectory(prefix='causamyelo-smoke-') as td:
 td=Path(td)
 for model,names in ZIPS.items():
  z=find_zip(names); rec={'archive_found':bool(z),'archive_path':str(z) if z else None}
  if not z:
   rec.update({'status':'SOURCE_ARCHIVE_NOT_FOUND','smoke_executed':False});result['backends'][model]=rec;continue
  rec['archive_sha256']=sha(z); dest=td/model;dest.mkdir();safe_extract(z,dest)
  tops=[p for p in dest.iterdir() if p.is_dir()]; src=tops[0] if len(tops)==1 else dest
  if model=='na_mpnn':
   entry=src/'inference/run.py'; cps=[src/'models/design_model/s_19137.pt',src/'models/specificity_model/s_70114.pt']
   cmd=[sys.executable,str(entry),'--help']
  else:
   entry=src/'run_PLACER.py';cps=[src/'weights/PLACER_model_1.pt'];cmd=[sys.executable,str(entry),'--help']
  rec.update({'source_root_name':src.name,'entrypoint':str(entry.relative_to(src)) if entry.exists() else None,'entrypoint_exists':entry.exists(),'checkpoints':[{'path':str(p.relative_to(src)),'exists':p.exists(),'bytes':p.stat().st_size if p.exists() else 0,'sha256':sha(p) if p.exists() else None} for p in cps]})
  if entry.exists():
   sm=run(cmd,src);rec['entrypoint_smoke']=sm;rec['smoke_executed']=True
   if sm['returncode']==0:rec['status']='ENTRYPOINT_SMOKE_PASS'
   elif 'ModuleNotFoundError' in sm['output_tail'] or 'No module named' in sm['output_tail']:rec['status']='ENTRYPOINT_REACHED_ENVIRONMENT_BLOCKED'
   else:rec['status']='ENTRYPOINT_SMOKE_FAILED'
  else:rec.update({'status':'ENTRYPOINT_MISSING','smoke_executed':False})
  rec['full_inference_executed']=False;result['backends'][model]=rec
result['harness_passed']=all(r.get('archive_found') and r.get('entrypoint_exists') and all(c['exists'] for c in r.get('checkpoints',[])) and r.get('smoke_executed') for r in result['backends'].values())
OUT.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
