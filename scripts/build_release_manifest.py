from pathlib import Path
import hashlib,json,datetime,stat
ROOT=Path(__file__).resolve().parents[1]
EXACT_EXCLUDE={'release_manifest.json','evidence/v1.0.0_ledger.jsonl','evidence/genai_ledger.jsonl','evidence/design_studio_ledger.jsonl','examples/therapeutic_candidate_v1.0.0.json'}
PREFIX_EXCLUDE=('reports/v1.0/','.venv/','.pytest_cache/','__pycache__/','workspace/')
SUFFIX_EXCLUDE=('.pyc','.zip')
def excluded(rel):
    if rel in EXACT_EXCLUDE or rel.endswith(SUFFIX_EXCLUDE) or '/__pycache__/' in rel:return True
    if any(rel.startswith(x) for x in PREFIX_EXCLUDE):return True
    if rel.startswith('reports/v1.1/'):
        stable_release_evidence = (
            rel.startswith('reports/v1.1/stable/')
            or rel in {
                'reports/v1.1/rc/browser_e2e.json',
                'reports/v1.1/rc/browser_e2e_design_studio.png',
                'reports/v1.1/rc/v1.1.0-rc_exit_criterion.json',
            }
        )
        if not stable_release_evidence:
            return True
    return False
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for c in iter(lambda:f.read(1<<20),b''):h.update(c)
 return h.hexdigest()
files=[]
for p in sorted(ROOT.rglob('*')):
 if not p.is_file():continue
 rel=p.relative_to(ROOT).as_posix()
 if excluded(rel):continue
 mode=stat.S_IMODE(p.stat().st_mode)
 files.append({'path':rel,'bytes':p.stat().st_size,'sha256':digest(p),'mode':oct(mode)})
out={'manifest_version':'1.1.0','release':'1.1.0','generated_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'policy':'Immutable source/release files, stable release evidence, publication atlas, retained RC browser proof and screenshots are tracked. Mutable runtime workspaces, local environments, v1.0 runtime reports and caches are regenerated and excluded.','files':files,'runner_mode':oct(stat.S_IMODE((ROOT/'run.sh').stat().st_mode))}
(ROOT/'release_manifest.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'files':len(files),'release':'1.1.0','runner_mode':out['runner_mode']},indent=2))
