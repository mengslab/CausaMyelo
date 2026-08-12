from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]

def test_v090_release_gate_passes():
    r=json.loads((ROOT/'reports'/'v0.9.0_exit_criterion.json').read_text())
    assert r['exit_criterion_passed'] is True
    assert r['metrics']['spatial']['mean_r2'] >= r['thresholds']['minimum_spatial_mean_r2']
    assert r['metrics']['mean_r2_gain_vs_intrinsic'] >= r['thresholds']['minimum_mean_r2_gain_vs_intrinsic']

def test_v090_splits_and_freezes_are_clean():
    r=json.loads((ROOT/'reports'/'v0.9.0_exit_criterion.json').read_text())
    assert r['leakage_audit']['passed'] is True
    assert not r['leakage_audit']['retrospective_prospective_context_overlap']
    assert not r['leakage_audit']['prospective_closed_loop_context_overlap']
    assert r['model_freeze_sha256'] and r['experiment_freeze_sha256']
