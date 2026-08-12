from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from datetime import datetime, timezone
import json, threading, uuid, traceback


def now(): return datetime.now(timezone.utc).isoformat()

class JobManager:
    def __init__(self, root: str|Path, workers: int=3):
        self.root=Path(root); self.root.mkdir(parents=True,exist_ok=True)
        self.pool=ThreadPoolExecutor(max_workers=workers,thread_name_prefix='causamyelo')
        self.lock=threading.Lock()
    def _path(self,jid): return self.root/f'{jid}.json'
    def _write(self,j):
        # Atomic persistence so UI polling never observes a truncated JSON file.
        with self.lock:
            target=self._path(j['job_id']); tmp=target.with_suffix('.json.tmp')
            tmp.write_text(json.dumps(j,indent=2,sort_keys=True))
            tmp.replace(target)
    def submit(self, kind: str, fn, payload: dict|None=None):
        jid=f'JOB-{uuid.uuid4().hex[:10]}'
        j={'job_id':jid,'kind':kind,'status':'QUEUED','submitted_at':now(),'started_at':None,'finished_at':None,'payload':payload or {},'result':None,'error':None}
        self._write(j)
        def work():
            j['status']='RUNNING'; j['started_at']=now(); self._write(j)
            try:
                result=fn(); j['status']='COMPLETED'; j['result']=result
            except Exception as e:
                name=type(e).__name__
                if name=='EnvironmentBlocked': j['status']='BLOCKED_ENVIRONMENT'
                else:j['status']='FAILED'
                j['error']=f'{name}: {e}\n{traceback.format_exc()}'
            j['finished_at']=now(); self._write(j)
        self.pool.submit(work); return j
    def list(self):
        out=[]
        for f in sorted(self.root.glob('*.json'), key=lambda x:x.stat().st_mtime, reverse=True):
            try: out.append(json.loads(f.read_text()))
            except Exception: pass
        return out
    def get(self,jid):
        p=self._path(jid)
        if not p.exists(): raise FileNotFoundError(jid)
        return json.loads(p.read_text())
