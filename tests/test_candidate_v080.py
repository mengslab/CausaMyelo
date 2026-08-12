import json
from pathlib import Path
from causamyelo.schemas.candidate import TherapeuticCandidate

ROOT=Path(__file__).resolve().parents[1]

def test_v080_candidate_example_validates():
    obj=json.loads((ROOT/'examples'/'therapeutic_candidate_v0.8.0.json').read_text())
    c=TherapeuticCandidate.model_validate(obj)
    assert len(c.generated_therapeutic_candidates) >= 1
    assert all(x.selection_objective=='whole_cell_state' for x in c.generated_therapeutic_candidates)
    assert all(x.quality is not None and x.quality.biological_molecular_prediction is False for x in c.generated_therapeutic_candidates)
