import json
import pandas as pd
from causamyelo.cycle1.experiment import freeze_experiment


def test_cycle1_packet_remains_draft_without_real_model(tmp_path):
    freeze_experiment(tmp_path,model_available=False)
    f=json.loads((tmp_path/'reports/v1.0/cycle1/cycle1_experiment_freeze.json').read_text())
    lims=pd.read_csv(tmp_path/'integrations/cycle1/cycle1_lims_experiment_contract.csv')
    assert f['experiment_freeze_sha256'] is None
    assert f['frozen_before_results'] is False
    assert set(lims.status)=={'DRAFT_AWAITING_MODEL'}


def test_cycle1_packet_freezes_after_real_model(tmp_path):
    freeze_experiment(tmp_path,model_available=True)
    f=json.loads((tmp_path/'reports/v1.0/cycle1/cycle1_experiment_freeze.json').read_text())
    lims=pd.read_csv(tmp_path/'integrations/cycle1/cycle1_lims_experiment_contract.csv')
    assert len(f['experiment_freeze_sha256'])==64
    assert f['frozen_before_results'] is True
    assert set(lims.status)=={'FROZEN_AWAITING_EXECUTION'}
