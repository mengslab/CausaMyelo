from __future__ import annotations
from pathlib import Path
from datetime import datetime, timezone
import json, uuid

def now():return datetime.now(timezone.utc).isoformat()

class GenAIEvidenceLedger:
    def __init__(self,path): self.path=Path(path); self.path.parent.mkdir(parents=True,exist_ok=True)
    def append(self,record):
        r=dict(record); r.setdefault('evidence_id','EV-GENAI-'+uuid.uuid4().hex[:12]); r.setdefault('timestamp',now()); r.setdefault('record_type','genai_run')
        with self.path.open('a') as f:f.write(json.dumps(r,sort_keys=True)+'\n')
        return r['evidence_id']
    def list(self):
        out=[]
        if not self.path.exists():return out
        for line in self.path.read_text().splitlines():
            try:out.append(json.loads(line))
            except Exception:pass
        return out
