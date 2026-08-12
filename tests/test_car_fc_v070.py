import json
from pathlib import Path
import pandas as pd
from causamyelo.car_fc import CARFcArchitecture, LocalFcRInteractionModel, HostAPCModel, PREDEFINED_CAR_FC_BASELINES
from causamyelo.schemas.candidate import TherapeuticCandidate

ROOT=Path(__file__).resolve().parents[1]

def test_fcr_proxy_is_explicitly_nonbiological():
    d=PREDEFINED_CAR_FC_BASELINES[0]
    p=LocalFcRInteractionModel().predict(d,{"host_innate_receptivity":.7,"host_inhibitory_tone":.3})
    assert p.biological_binding_prediction is False
    assert p.host_phagocyte_engagement>0

def test_host_apc_model_exposes_cross_presentation_and_tcell_activation():
    d=PREDEFINED_CAR_FC_BASELINES[0]; f=LocalFcRInteractionModel().predict(d,{"host_innate_receptivity":.7,"host_inhibitory_tone":.3})
    out=HostAPCModel().predict(.7,f,.8,{"resilience":.7,"terminal_upr":.2,"mitochondrial_reserve":.7},{"host_apc_health":.75,"host_tcell_receptivity":.7})
    assert out['cross_presentation']>0 and out['endogenous_tcell_activation']>0

def test_v070_release_gate_passes_with_safe_routing_winner():
    r=json.loads((ROOT/'reports'/'v0.7.0_exit_criterion.json').read_text())
    assert r['exit_criterion_passed'] is True
    assert r['gate_checks']['at_least_one_safe_routing_winner'] is True
    assert len(r['prospective_winners'])>=1

def test_v070_winners_respect_safety_ceilings():
    r=json.loads((ROOT/'reports'/'v0.7.0_exit_criterion.json').read_text()); th=r['thresholds']
    for w in r['prospective_winners']:
        assert w['inflammatory_liability'] <= th['maximum_inflammatory_liability']
        assert w['off_target_liability'] <= th['maximum_off_target_liability']
        assert w['safe_donor_fraction'] >= th['minimum_safe_donor_fraction']

def test_v070_antigen_routing_components_are_exported():
    x=pd.read_csv(ROOT/'reports'/'host_apc_antigen_routing.csv')
    for c in ['direct_phagocytosis','host_phagocyte_recruitment','antigen_acquisition','cross_presentation','endogenous_tcell_activation','antigen_routing_score']:
        assert c in x.columns

def test_v070_candidate_example_validates():
    d=json.loads((ROOT/'examples'/'therapeutic_candidate_v0.7.0.json').read_text()); c=TherapeuticCandidate.model_validate(d)
    assert c.generated_car_fc_candidates
    assert c.generated_car_fc_candidates[0].fcr_interaction.biological_binding_prediction is False
