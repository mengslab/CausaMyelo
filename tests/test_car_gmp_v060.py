import json
from pathlib import Path
import pandas as pd
import pytest
from causamyelo.car_gmp import CARArchitecture, LocalStructureProxy, LocalBinderFeatureAdapter, EXTERNAL_ADAPTERS
from causamyelo.schemas.candidate import TherapeuticCandidate

ROOT=Path(__file__).resolve().parents[1]

def test_modular_car_and_structure_proxy_are_id_invariant():
    a=CARArchitecture('A','BND-D','H-medium','TM-CD8like','SIG-FcRgamma','EXP-myeloid',.80,'CLOCK-BASELINE')
    b=CARArchitecture('B','BND-D','H-medium','TM-CD8like','SIG-FcRgamma','EXP-myeloid',.80,'CLOCK-BASELINE')
    pa=LocalStructureProxy().predict(a); pb=LocalStructureProxy().predict(b)
    assert pa.fold_confidence==pytest.approx(pb.fold_confidence)
    assert pa.interface_confidence==pytest.approx(pb.interface_confidence)
    assert pa.biological_structure_prediction is False

def test_binder_adapter_operational_and_external_contracts_truthful():
    r=LocalBinderFeatureAdapter().encode('BND-A')
    assert r.bundled and len(r.embedding)==4
    assert all(not x.available() for x in EXTERNAL_ADAPTERS.values())

def test_v060_release_gate_passes_and_joint_winner_exists():
    r=json.loads((ROOT/'reports'/'v0.6.0_exit_criterion.json').read_text())
    assert r['exit_criterion_passed'] is True
    assert r['gate_checks']['at_least_one_joint_winner'] is True
    assert len(r['prospective_winners'])>=1

def test_v060_metabolic_conditioning_ablation_is_positive_on_both_axes():
    x=pd.read_csv(ROOT/'reports'/'metabolic_conditioning_ablation.csv')
    assert x['manufacturing_clock_benefit'].mean()>0
    assert x['function_clock_benefit'].mean()>0

def test_v060_candidate_example_validates_against_model():
    d=json.loads((ROOT/'examples'/'therapeutic_candidate_v0.6.0.json').read_text())
    c=TherapeuticCandidate.model_validate(d)
    assert c.generated_car_gmp_candidates
    assert c.generated_car_gmp_candidates[0].structure_prediction.biological_structure_prediction is False
