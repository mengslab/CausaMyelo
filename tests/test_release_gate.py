from pathlib import Path
import json


def test_generated_release_report_passes_when_present():
    p=Path(__file__).resolve().parents[1]/"reports"/"v0.3.0_exit_criterion.json"
    if not p.exists():
        return
    r=json.loads(p.read_text())
    assert r["leakage_audit"]["passed"]
    assert r["exit_criterion_passed"]
    assert r["split_provenance"]["heldout_intervention"]=="MPOi_XBP1_phase_pulsed"
