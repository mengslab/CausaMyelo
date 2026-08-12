from __future__ import annotations
from dataclasses import dataclass
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesRegressor
from .graph import SignedCausalGraph

@dataclass
class CausalPerturbationConfig:
    n_estimators:int=128
    min_samples_leaf:int=2
    random_state:int=41

class CausalPerturbationEngine:
    """Predict next-state intervention effects using biological state + causal intervention embedding."""
    def __init__(self,state_columns:list[str],graph_columns:list[str],history_columns:list[str],donor_columns:list[str],config:CausalPerturbationConfig|None=None):
        self.state_columns=list(state_columns); self.graph_columns=list(graph_columns); self.history_columns=list(history_columns); self.donor_columns=list(donor_columns)
        self.config=config or CausalPerturbationConfig(); self.targets=[]; self.model=None
    @property
    def feature_columns(self): return self.state_columns+self.graph_columns+self.history_columns+self.donor_columns+["delta_t_h","sin12","cos12","sin24","cos24"]
    def fit(self,df:pd.DataFrame,targets:list[str]):
        self.targets=list(targets)
        X=df[self.feature_columns].astype(float).fillna(0.0)
        Y=df[[f"delta__{t}" for t in self.targets]].astype(float)
        self.model=ExtraTreesRegressor(n_estimators=self.config.n_estimators,min_samples_leaf=self.config.min_samples_leaf,max_features=.85,random_state=self.config.random_state,n_jobs=1).fit(X,Y)
        return self
    def predict_delta(self,df:pd.DataFrame)->np.ndarray:
        return self.model.predict(df[self.feature_columns].astype(float).fillna(0.0))
    def predict_next(self,df:pd.DataFrame)->pd.DataFrame:
        D=self.predict_delta(df); out=df[["donor_id","intervention_id","time_h","next_time_h","delta_t_h"]].copy()
        for j,t in enumerate(self.targets):
            out[f"pred_delta__{t}"]=D[:,j]
            out[f"pred_next__{t}"]=df[t].to_numpy(float)+D[:,j]
        return out
    def save(self,path): joblib.dump(self,path)
    @classmethod
    def load(cls,path): return joblib.load(path)
