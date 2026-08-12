from causamyelo.schemas.candidate import TherapeuticCandidate, RealWorldDataLink, PlatformValidationStatus

def test_candidate_can_carry_real_world_evidence_and_validation_status():
    c=TherapeuticCandidate(candidate_id='T1',real_world_data=[RealWorldDataLink(asset_id='A',domain='gmp_longitudinal',source_type='internal_lab',status='ingested')],validation_status=PlatformValidationStatus())
    assert c.validation_status.status=='NOT_VALIDATED'
    assert c.real_world_data[0].asset_id=='A'
