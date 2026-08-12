from __future__ import annotations

def schedule_from_name(condition:str):
    def pulse(t,period=12.0,width=3.0,phase=0.0): return float(((t-phase)%period)<width)
    def fn(t:float):
        mpo=xbp1=0.0
        if condition=="MPOi_continuous": mpo=.50
        elif condition=="MPOi_pulsed": mpo=.80*pulse(t,12,3,0)
        elif condition=="XBP1_continuous": xbp1=.40
        elif condition=="XBP1_pulsed": xbp1=.76*pulse(t,12,3,3)
        elif condition=="MPOi_XBP1_phase_pulsed":
            mpo=.72*pulse(t,12,2.5,0); xbp1=.68*pulse(t,12,2.5,4.5)
        return mpo,xbp1
    return fn
