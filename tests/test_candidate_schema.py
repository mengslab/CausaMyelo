from causamyelo.schemas.candidate import TherapeuticCandidate, TemporalInterventionSpec, VirtualCellPrediction


def test_future_ready_candidate_roundtrip():
    c=TherapeuticCandidate(candidate_id="CM-0001")
    assert c.schema_version=="0.5.0"
    assert c.gmp_state.state_vector=={}
    assert c.virtual_cell.counterfactual_rollouts_ref is None
    assert c.car.status=="not_defined" and c.car_fc.status=="not_defined"
    assert c.prospective_experiment.status=="not_planned"


def test_dynamic_virtual_cell_refs_and_clock_schedule():
    c=TherapeuticCandidate(candidate_id="CM-0002",virtual_cell=VirtualCellPrediction(model_id="dynamic-virtual-gmp",model_version="0.3.0",dynamics_type="irregular_time_latent_state",counterfactual_rollouts_ref="reports/cf.csv"))
    c.metabolic_clock.interventions.append(TemporalInterventionSpec(intervention_id="INT-1",target_axis="MPO",schedule_type="pulsed",amplitude=.8,period_h=12,pulse_width_h=3))
    assert c.virtual_cell.model_version=="0.3.0"
    assert c.metabolic_clock.interventions[0].period_h==12
