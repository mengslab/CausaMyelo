from causamyelo.schemas.candidate import TherapeuticCandidate, SpatialTumorPrediction, ClosedLoopExperimentRecord

def test_candidate_accepts_digital_tumor_and_closed_loop():
    c=TherapeuticCandidate(candidate_id='X',digital_tumor=SpatialTumorPrediction(context_id='C',spatial_model_version='0.9.0'),closed_loop_experiments=[ClosedLoopExperimentRecord(experiment_id='E',context_id='C',therapy_id='T')])
    assert c.digital_tumor.context_id=='C'
    assert c.closed_loop_experiments[0].experiment_id=='E'
