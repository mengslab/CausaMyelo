from causamyelo.perturb import PerturbationComponent, PerturbationProgram

def test_pulse_and_dose_timing():
    c=PerturbationComponent("x","crispri","MPO",-1,.6,start_h=6,schedule_type="pulsed",period_h=12,pulse_width_h=3)
    p=PerturbationProgram("p",(c,))
    assert p.direct_stimulus(3).get("MPO",0)==0
    assert p.direct_stimulus(6)["MPO"]<0
    assert p.direct_stimulus(10).get("MPO",0)==0
