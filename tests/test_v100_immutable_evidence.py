from pathlib import Path
import json
from causamyelo.real_world.contracts import EvidenceBundle, RealDataAsset, ModelValidationEvidence
from causamyelo.validation_v100.gate import evaluate
ROOT=Path(__file__).resolve().parents[1]

def base():
    return EvidenceBundle.model_validate_json((ROOT/'configs/evidence_bundle_v1.0.0.json').read_text())

def test_ingested_label_without_file_and_hash_cannot_connect_real_data():
    b=base()
    b.real_data_assets.append(RealDataAsset(asset_id='FAKE',domain='gmp_longitudinal',title='missing',source_type='local_file',synthetic=False,status='ingested'))
    r=evaluate(b,ROOT)
    assert 'gmp_longitudinal' not in r['criteria']['real_data_connected']['connected_domains']

def test_pass_boolean_without_report_and_freeze_cannot_validate_model():
    b=base()
    b.model_validations.append(ModelValidationEvidence(evidence_id='FAKE-M',task='gmp_state',synthetic=False,prospective=True,primary_metric='balanced_accuracy',primary_value=1.0,passed=True))
    assert evaluate(b,ROOT)['criteria']['validated_gmp_state_model']['passed'] is False
