from pathlib import Path
import hashlib, json
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
REG=ROOT/'data'/'real'/'registry.json'; OUT=ROOT/'reports'/'v1.0'
OUT.mkdir(parents=True,exist_ok=True)
r=json.loads(REG.read_text()); rows=[]
for a in r['assets']:
    b=dict(a)
    p=b.get('local_path')
    b['local_exists']=bool(p and (ROOT/p).exists())
    if b['local_exists']:
        h=hashlib.sha256((ROOT/p).read_bytes()).hexdigest(); b['computed_sha256']=h
    else: b['computed_sha256']=None
    rows.append(b)
pd.DataFrame(rows).to_csv(OUT/'real_data_inventory.csv',index=False)
summary={
 'release':'1.0.0','assets':len(rows),
 'metadata_only':sum(x.get('status')=='metadata_only' for x in rows),
 'ingested_real_assets':sum((not x.get('synthetic',False)) and x.get('status') in {'ingested','validated'} and x.get('local_exists',False) for x in rows),
 'truthfulness_rule':r['truthfulness_rule']
}
(OUT/'real_data_inventory.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))
