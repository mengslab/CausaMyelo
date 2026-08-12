from __future__ import annotations
from pathlib import Path
from datetime import datetime, timezone
import json, re, uuid


def _now():
    return datetime.now(timezone.utc).isoformat()


def _slug(text: str) -> str:
    s=re.sub(r'[^A-Za-z0-9._-]+','-', text.strip()).strip('-').lower()
    return s or f'project-{uuid.uuid4().hex[:8]}'


class ProjectStore:
    def __init__(self, root: str|Path):
        self.root=Path(root); self.root.mkdir(parents=True, exist_ok=True)

    def ensure_default(self) -> dict:
        p=self.root/'gse150344-reference'
        manifest=p/'project.json'
        if not manifest.exists():
            p.mkdir(parents=True,exist_ok=True)
            data={
                'project_id':'gse150344-reference',
                'name':'GSE150344 GMP-state Reference',
                'description':'Real public GMP-state reference/transfer project. GSE150344 is cross-sectional, not longitudinal.',
                'created_at':_now(), 'updated_at':_now(),
                'dataset_ids':['GSE150344'],
                'workflow_stage':'GMP_STATE_REFERENCE',
                'platform_validation_status':'NOT_VALIDATED',
                'longitudinal_temporal_model_locked':True,
            }
            manifest.write_text(json.dumps(data,indent=2,sort_keys=True))
        return json.loads(manifest.read_text())

    def list(self):
        self.ensure_default()
        out=[]
        for f in sorted(self.root.glob('*/project.json')):
            try: out.append(json.loads(f.read_text()))
            except Exception: pass
        return out

    def create(self, name: str, description: str=''):
        pid=_slug(name)
        p=self.root/pid
        if p.exists(): pid=f'{pid}-{uuid.uuid4().hex[:6]}'; p=self.root/pid
        p.mkdir(parents=True)
        data={'project_id':pid,'name':name,'description':description,'created_at':_now(),'updated_at':_now(),
              'dataset_ids':[],'workflow_stage':'DATA_SELECTION','platform_validation_status':'NOT_VALIDATED',
              'longitudinal_temporal_model_locked':True}
        (p/'project.json').write_text(json.dumps(data,indent=2,sort_keys=True))
        return data

    def get(self, project_id: str):
        f=self.root/project_id/'project.json'
        if not f.exists(): raise FileNotFoundError(project_id)
        return json.loads(f.read_text())
