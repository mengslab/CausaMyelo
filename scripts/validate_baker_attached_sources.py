#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,json,subprocess,tempfile,zipfile,shutil,sys
ROOT=Path(__file__).resolve().parents[1]
MAN=json.loads((ROOT/'manifests/genai/baker_package_manifest.json').read_text())
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for c in iter(lambda:f.read(1024*1024),b''):h.update(c)
 return h.hexdigest()
def find_archive(pkg,dirs):
 for d in dirs:
  for n in pkg['archive_names']:
   p=Path(d).expanduser()/n
   if p.exists():return p.resolve()
 return None
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--search',action='append',default=[]);ap.add_argument('--output',default='reports/v1.1/beta/upstream_source_contracts.json');a=ap.parse_args()
 dirs=a.search+[str(Path.home()/'Downloads'),str(ROOT.parent),'/mnt/data'];out={'release':'1.1.0-beta','source_contracts':[],'all_reviewed_packages_found':True}
 for pkg in MAN['packages']:
  arc=find_archive(pkg,dirs);rec={'model_id':pkg['model_id'],'archive_found':bool(arc),'archive_path':str(arc) if arc else None,'known_archive':False,'entrypoint_exists':False,'bundled_checkpoints_present':False,'upstream_commit':pkg['upstream_commit'],'operational_target':pkg.get('operational_target',False)}
  if arc:
   rec['archive_sha256']=sha(arc);rec['known_archive']=rec['archive_sha256']==pkg.get('known_archive_sha256')
   with tempfile.TemporaryDirectory() as td:
    with zipfile.ZipFile(arc) as z:z.extractall(td)
    dirs2=[x for x in Path(td).iterdir() if x.is_dir()];src=dirs2[0] if dirs2 else Path(td)
    ep=pkg['entrypoint'];
    if ep.startswith('python -m '): rec['entrypoint_exists']=(src/'rf2aa/run_inference.py').exists()
    else: rec['entrypoint_exists']=(src/ep).exists()
    cps=pkg.get('bundled_checkpoints',[]);rec['bundled_checkpoints_present']=all((src/x).exists() for x in cps) if cps else None
    if pkg['model_id']=='NA-MPNN':
     r=subprocess.run([sys.executable,str(src/'inference/run.py'),'--help'],capture_output=True,text=True);rec['cli_help_exit_code']=r.returncode;rec['cli_contract_valid']=r.returncode==0 and '--checkpoint_na_mpnn' in r.stdout and '--mode' in r.stdout
    if pkg['model_id']=='PLACER':
     txt=(src/'run_PLACER.py').read_text();rec['cli_contract_valid']=all(x in txt for x in ["'--ifile'","'--odir'","'--nsamples'","'--weights'"])
  else:out['all_reviewed_packages_found']=False
  out['source_contracts'].append(rec)
 p=ROOT/a.output;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(out,indent=2,sort_keys=True));print(json.dumps(out,indent=2))
if __name__=='__main__':main()
