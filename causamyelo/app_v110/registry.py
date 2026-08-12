from __future__ import annotations
from pathlib import Path
import json


def load_models(root: str|Path, genai_studio=None):
    root=Path(root); models=[]
    f=root/'models/registry.json'
    if f.exists():
        try:
            raw=json.loads(f.read_text())
            for m in raw.get('models',[]):
                x=dict(m);x.setdefault('family','CausaMyelo');x.setdefault('status','REGISTERED');models.append(x)
        except Exception:pass
    ref=root/'models/gmp_reference/gse150344_gmp_state_reference.joblib';status=root/'reports/v1.0/reference/reference_status.json';state='NOT_BUILT'
    if status.exists():
        try:state=json.loads(status.read_text()).get('state',state)
        except Exception:pass
    models.insert(0,{'model_id':'GSE150344_GMP_STATE_REFERENCE','model_version':'1.0.0','family':'CausaMyelo real-data reference','task':'mouse HSPC state reference and GMP transfer','status':state,'artifact_path':str(ref.relative_to(root)) if ref.exists() else None,'compute':'CPU','truthfulness':'Real reference becomes frozen only from verified GEO data; not temporal/prospective validation.'})
    if genai_studio:
        for m in genai_studio.model_descriptors():
            mm=dict(m);mm['compute']='/'.join(mm.get('execution_profiles') or ['environment needed']);models.append(mm)
    return models
