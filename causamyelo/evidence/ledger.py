from __future__ import annotations
from pathlib import Path
import json
from causamyelo.schemas.evidence import EvidenceRecord

class EvidenceLedger:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.touch(exist_ok=True)

    def append(self, record: EvidenceRecord):
        with self.path.open("a") as f:
            f.write(record.model_dump_json() + "\n")

    def read_all(self):
        rows=[]
        for line in self.path.read_text().splitlines():
            if line.strip(): rows.append(json.loads(line))
        return rows
