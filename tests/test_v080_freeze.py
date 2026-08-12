import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def test_v080_freeze_and_split_audit():
    r=json.loads((ROOT/'reports'/'v0.8.0_exit_criterion.json').read_text())
    f=json.loads((ROOT/'reports'/'generated_therapeutics_frozen.json').read_text())
    assert len(f['freeze_sha256'])==64
    assert f['freeze_sha256']==r['generative_search']['freeze_sha256']
    assert r['leakage_audit']['retrospective_prospective_donor_overlap']==[]
    assert r['leakage_audit']['oracle_called_before_freeze'] is False
