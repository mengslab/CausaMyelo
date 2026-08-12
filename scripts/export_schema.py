from pathlib import Path
import json
from causamyelo.schemas.candidate import TherapeuticCandidate

ROOT = Path(__file__).resolve().parents[1]
out = ROOT / "schemas" / "therapeutic_candidate.schema.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(TherapeuticCandidate.model_json_schema(), indent=2))
print(out)
