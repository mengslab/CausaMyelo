from causamyelo.virtual_gmp.counterfactual import schedule_from_name


def test_unseen_combo_schedule_is_compositional():
    f=schedule_from_name("MPOi_XBP1_phase_pulsed")
    mpo0,xbp0=f(0); mpo5,xbp5=f(5)
    assert mpo0>0 and xbp0==0
    assert xbp5>0
