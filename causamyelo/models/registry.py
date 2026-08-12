from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
import hashlib, json

class ModelRegistry:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text(json.dumps({"registry_version": "0.3.0", "models": []}, indent=2))

    def read(self):
        return json.loads(self.path.read_text())

    def register(self, model_id: str, model_version: str, task: str, artifact_path: str, training_manifest: dict, metrics: dict):
        reg = self.read()
        payload = json.dumps(training_manifest, sort_keys=True).encode()
        record = {
            "model_id": model_id, "model_version": model_version, "task": task,
            "artifact_path": artifact_path,
            "training_manifest_sha256": hashlib.sha256(payload).hexdigest(),
            "metrics": metrics,
            "registered_at": datetime.now(timezone.utc).isoformat(),
        }
        reg["registry_version"] = "0.3.0"
        reg["models"] = [m for m in reg["models"] if not (m["model_id"] == model_id and m["model_version"] == model_version)] + [record]
        self.path.write_text(json.dumps(reg, indent=2))
        return record
