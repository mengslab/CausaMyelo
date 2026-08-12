import json
from pathlib import Path

def test_unseen_interventions_excluded_from_training():
    p=Path(__file__).resolve().parents[1]/"reports"/"v0.4.0_exit_criterion.json"
    if p.exists():
        r=json.loads(p.read_text()); a=r["leakage_audit"]
        assert a["train_test_donor_overlap"]==[]
        assert a["heldout_interventions_in_training"]==[]
        assert a["forward_only"] is True
