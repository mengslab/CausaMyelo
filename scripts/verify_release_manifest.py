from pathlib import Path
import hashlib,json,sys,stat
ROOT=Path(__file__).resolve().parents[1];MAN=ROOT/'release_manifest.json';OUT=ROOT/'reports/v1.0/manifest_verification.json'
def h(p):
 x=hashlib.sha256()
 with p.open('rb') as f:
  for c in iter(lambda:f.read(1<<20),b''):x.update(c)
 return x.hexdigest()
if not MAN.exists():result={'passed':False,'error':'release_manifest.json missing','checked':0,'missing':[],'mismatched':[],'mode_mismatched':[]}
else:
 m=json.loads(MAN.read_text());missing=[];mismatch=[];mode_mismatch=[];checked=0
 for rec in m.get('files',[]):
  p=ROOT/rec['path']
  if not p.exists():missing.append(rec['path']);continue
  checked+=1
  if h(p)!=rec['sha256']:mismatch.append(rec['path'])
  if rec.get('mode') and oct(stat.S_IMODE(p.stat().st_mode))!=rec['mode']:mode_mismatch.append(rec['path'])
 result={'passed':not missing and not mismatch and not mode_mismatch,'checked':checked,'missing':missing,'mismatched':mismatch,'mode_mismatched':mode_mismatch,'manifest_version':m.get('manifest_version'),'release':m.get('release')}
OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2));sys.exit(0 if result['passed'] else 4)
