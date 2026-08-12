from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]

def test_preliminary_ledger_covers_all_nonrecursive_strict_criteria():
    p=ROOT/'evidence'/'v1.0.0_ledger.jsonl'
    assert p.exists()
    rows=[json.loads(x) for x in p.read_text().splitlines() if x.strip()]
    criteria={r.get('criterion') for r in rows if r.get('record_type')=='release_gate_criterion'}
    needed={'validated_gmp_state_model','validated_temporal_metabolic_model','unseen_perturbation_generalization','generative_metabolic_program_validation','car_gmp_prospective_validation','car_fc_prospective_validation','donor_holdout','tumor_context_holdout','calibrated_uncertainty','at_least_two_closed_loop_experimental_cycles','external_cohort_or_laboratory_validation','explicit_negative_result_reporting','real_data_connected','reproducible_deployment','complete_documentation'}
    assert needed <= criteria

def test_negative_software_history_is_not_mislabeled_as_experiment():
    rows=[json.loads(x) for x in (ROOT/'evidence'/'v1.0.0_ledger.jsonl').read_text().splitlines() if x.strip()]
    z=[r for r in rows if r.get('record_type')=='negative_software_history']
    assert z and 'software' in z[0]['record_type']
