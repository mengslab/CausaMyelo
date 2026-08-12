from __future__ import annotations
import numpy as np


class ConformalIntervals:
    """Simple split-conformal absolute-residual intervals for trajectory outputs."""
    def __init__(self,coverage:float=0.90):
        if not 0<coverage<1: raise ValueError("coverage must be in (0,1)")
        self.coverage=coverage; self.quantiles={}

    def fit(self,y_true:dict[str,np.ndarray],y_pred:dict[str,np.ndarray]):
        alpha=1-self.coverage
        for k in y_true:
            r=np.abs(np.asarray(y_true[k])-np.asarray(y_pred[k]))
            q=float(np.quantile(r,min(1.0,np.ceil((len(r)+1)*(1-alpha))/max(len(r),1)),method="higher")) if len(r) else float("nan")
            self.quantiles[k]=q
        return self

    def interval(self,name:str,pred):
        q=self.quantiles[name]; p=np.asarray(pred,dtype=float)
        return p-q,p+q

    def empirical_coverage(self,name:str,y_true,y_pred)->float:
        lo,hi=self.interval(name,y_pred); y=np.asarray(y_true,dtype=float)
        return float(np.mean((y>=lo)&(y<=hi)))
