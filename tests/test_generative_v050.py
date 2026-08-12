import json
from pathlib import Path
from causamyelo.generative import GenerativeComponent, GenerativeProgram, program_features

ROOT=Path(__file__).resolve().parents[1]

def test_temporal_component_is_time_structured():
    c=GenerativeComponent("x","XBP1a",.5,6,36,"pulsed",12,3,0)
    assert c.activity_at(3)==0
    assert c.activity_at(6)>0
    assert c.activity_at(10)==0

def test_program_features_encode_all_design_domains():
    p=GenerativeProgram("p",(
        GenerativeComponent("a","XBP1a",.5,0,48,"pulsed"),
        GenerativeComponent("b","MPOi",.4,0,48,"continuous"),
        GenerativeComponent("c","AMPKa",.4,6,42,"sinusoidal"),
        GenerativeComponent("d","IL3",.3,36,24,"pulsed"),
    ))
    f=program_features(p)
    assert all(f[f"domain__{d}"]==1 for d in ["upr","redox","metabolic","cytokine"])
    assert f["late_exposure__IL3"]>0

def test_v050_freeze_precedes_synthetic_outcomes():
    r=json.loads((ROOT/"reports"/"v0.5.0_exit_criterion.json").read_text())
    assert r["leakage_audit"]["oracle_called_before_freeze"] is False
    assert r["leakage_audit"]["prospective_outcomes_used_for_generation"] is False
    assert len(r["generative_search"]["freeze_sha256"])==64

def test_v050_release_gate_passes_and_covers_domains():
    r=json.loads((ROOT/"reports"/"v0.5.0_exit_criterion.json").read_text())
    assert r["exit_criterion_passed"] is True
    assert r["gate_checks"]["all_requested_domains_generated"] is True
    assert r["gate_checks"]["time_structured_cytokine_sequence_generated"] is True
    assert r["gate_checks"]["at_least_one_joint_winner"] is True
