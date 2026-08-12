import numpy as np
from causamyelo.virtual_gmp.uncertainty import ConformalIntervals


def test_split_conformal_interval_has_positive_width():
    y=np.array([0.,1.,2.,3.,4.]); p=np.array([.1,.9,2.2,2.8,4.1])
    c=ConformalIntervals(.8).fit({"y":y},{"y":p})
    lo,hi=c.interval("y",p)
    assert np.all(hi>=lo)
    assert c.quantiles["y"]>0
