import numpy as np
from causamyelo.clock.rhythm import decompose_series
from causamyelo.clock.interventions import TemporalIntervention


def test_harmonic_decomposition_recovers_12h_component_under_irregular_sampling():
    t=np.array([0,2,5,8,11,14,18,22,27,31,36,41,47,52,58,64,70],dtype=float)
    y=2+.7*np.cos(2*np.pi*(t-3)/12)+.2*np.cos(2*np.pi*t/24)
    r=decompose_series(t,y)
    assert abs(r["amp_12h"]-.7)<.08
    assert r["harmonic_r2"]>.97


def test_pulsed_intervention_schedule():
    x=TemporalIntervention("i","MPO","pulsed",amplitude=.8,period_h=12,pulse_width_h=3)
    assert x.value_at(0)==.8 and x.value_at(4)==0 and x.value_at(12)==.8
