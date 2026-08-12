from causamyelo.schemas.candidate import TherapeuticCandidate, GeneratedMetabolicClockProgram, GeneratedClockComponent

def test_candidate_can_hold_generated_clock_program():
    g=GeneratedMetabolicClockProgram(program_id="GEN-1",status="frozen",components=[GeneratedClockComponent(component_id="c1",domain="upr",action="XBP1a",target="XBP1",modality="pharmacology",dose=.4,start_h=0,duration_h=24,schedule_type="pulsed")],predicted_objectives={"expansion_gain":.1})
    c=TherapeuticCandidate(candidate_id="CM-X",generated_metabolic_clock_programs=[g])
    assert c.schema_version=="0.5.0"
    assert c.generated_metabolic_clock_programs[0].components[0].domain=="upr"
