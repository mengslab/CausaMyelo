import json
from pathlib import Path

def test_v040_release_gate_passed_if_report_exists():
    p=Path(__file__).resolve().parents[1]/"reports"/"v0.4.0_exit_criterion.json"
    if p.exists():
        r=json.loads(p.read_text()); assert r["exit_criterion_passed"] is True
        assert r["metrics"]["causal_engine"]["primary_mean_r2"] > r["metrics"]["expression_matching"]["primary_mean_r2"]
        assert r["metrics"]["causal_engine"]["primary_mean_r2"] > r["metrics"]["nearest_neighbor"]["primary_mean_r2"]
