from __future__ import annotations
from pathlib import Path
import hashlib, json, urllib.request, urllib.parse

class PublicReferenceAdapter:
    """Network-on-demand reference adapter. Never called by the default v1.0 run."""
    @staticmethod
    def zenodo_record(record_id: str) -> dict:
        url=f'https://zenodo.org/api/records/{urllib.parse.quote(str(record_id))}'
        with urllib.request.urlopen(url,timeout=30) as r:
            return json.loads(r.read().decode('utf-8'))

    @staticmethod
    def geo_quick(accession: str) -> str:
        acc=urllib.parse.quote(accession)
        url=f'https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc={acc}&targ=self&form=text&view=quick'
        with urllib.request.urlopen(url,timeout=30) as r:
            return r.read().decode('utf-8',errors='replace')

class LocalRealDataAdapter:
    @staticmethod
    def sha256(path: str | Path) -> str:
        p=Path(path); h=hashlib.sha256()
        with p.open('rb') as f:
            for chunk in iter(lambda:f.read(1<<20),b''): h.update(chunk)
        return h.hexdigest()

    @classmethod
    def registerable_record(cls,path: str | Path, *, asset_id: str, domain: str, title: str, lab_id: str | None=None, cohort_id: str | None=None) -> dict:
        p=Path(path).resolve()
        return {'asset_id':asset_id,'domain':domain,'title':title,'source_type':'local_file','synthetic':False,'local_path':str(p),'sha256':cls.sha256(p),'lab_id':lab_id,'cohort_id':cohort_id,'status':'ingested'}
