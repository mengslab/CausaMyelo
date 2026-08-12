from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]

def test_cycle1_default_release_is_truthfully_incomplete():
    p=ROOT/'reports/v1.0/cycle1/cycle1_status.json'
    assert p.exists()
    s=json.loads(p.read_text())
    # The distributed package contains no fabricated wet-lab result file.
    assert s['cycle1_completed'] is False
    assert s['state'] in {'AWAITING_REAL_GMP_DATA','MODEL_FROZEN_AWAITING_WETLAB','RESULTS_INGESTED_CALIBRATION_PENDING'}
