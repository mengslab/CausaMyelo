from pathlib import Path
import json
from causamyelo.real_world.contracts import EvidenceBundle
from causamyelo.validation_v100.gate import evaluate
ROOT=Path(__file__).resolve().parents[1]

def test_bundled_v100_is_not_falsely_validated():
    b=EvidenceBundle.model_validate_json((ROOT/'configs/evidence_bundle_v1.0.0.json').read_text())
    r=evaluate(b,ROOT)
    assert r['platform_validation_status']=='NOT_VALIDATED'
    assert r['exit_criterion_passed'] is False

def test_synthetic_prior_success_cannot_satisfy_biological_gate():
    b=EvidenceBundle.model_validate_json((ROOT/'configs/evidence_bundle_v1.0.0.json').read_text())
    r=evaluate(b,ROOT)
    assert r['criteria']['generative_metabolic_program_validation']['passed'] is False
    assert r['criteria']['car_gmp_prospective_validation']['passed'] is False
    assert r['criteria']['car_fc_prospective_validation']['passed'] is False

def test_metadata_only_public_references_do_not_count_as_connected_real_data():
    b=EvidenceBundle.model_validate_json((ROOT/'configs/evidence_bundle_v1.0.0.json').read_text())
    r=evaluate(b,ROOT)
    assert r['criteria']['real_data_connected']['passed'] is False
