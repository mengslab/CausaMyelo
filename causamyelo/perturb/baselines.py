from __future__ import annotations
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.neighbors import NearestNeighbors
from sklearn.linear_model import Ridge

class ExpressionMatchingBaseline:
    """Borrow the response of the most expression/state-similar training observation; ignores perturbation identity."""
    def __init__(self,state_columns:list[str],targets:list[str]): self.state_columns=state_columns; self.targets=targets
    def fit(self,train:pd.DataFrame):
        self.scaler=StandardScaler().fit(train[self.state_columns]); X=self.scaler.transform(train[self.state_columns]); self.nn=NearestNeighbors(n_neighbors=1).fit(X); self.train=train.reset_index(drop=True); return self
    def predict_delta(self,test:pd.DataFrame):
        X=self.scaler.transform(test[self.state_columns]); idx=self.nn.kneighbors(X,return_distance=False)[:,0]
        return self.train.loc[idx,[f"delta__{t}" for t in self.targets]].to_numpy(float)

class NearestInterventionBaseline:
    """Nearest-neighbor comparator using state plus simple direct intervention descriptors, but no graph propagation/history composition."""
    def __init__(self,state_columns:list[str],direct_columns:list[str],targets:list[str]): self.cols=state_columns+direct_columns+["delta_t_h"]; self.targets=targets
    def fit(self,train:pd.DataFrame):
        self.scaler=StandardScaler().fit(train[self.cols]); X=self.scaler.transform(train[self.cols]); self.nn=NearestNeighbors(n_neighbors=3,weights=None if False else 'uniform') if False else NearestNeighbors(n_neighbors=3); self.nn.fit(X); self.train=train.reset_index(drop=True); return self
    def predict_delta(self,test:pd.DataFrame):
        X=self.scaler.transform(test[self.cols]); idx=self.nn.kneighbors(X,return_distance=False)
        vals=self.train[[f"delta__{t}" for t in self.targets]].to_numpy(float)
        return vals[idx].mean(axis=1)

class AdditiveComponentBaseline:
    """Linear additive baseline over direct component descriptors; intentionally no causal graph interactions."""
    def __init__(self,state_columns:list[str],direct_columns:list[str],targets:list[str]): self.cols=state_columns+direct_columns+["delta_t_h","sin12","cos12","sin24","cos24"]; self.targets=targets
    def fit(self,train:pd.DataFrame):
        self.models=[]
        X=train[self.cols].astype(float).fillna(0.0)
        for t in self.targets: self.models.append(Ridge(alpha=4.0).fit(X,train[f"delta__{t}"]))
        return self
    def predict_delta(self,test:pd.DataFrame):
        X=test[self.cols].astype(float).fillna(0.0)
        return np.column_stack([m.predict(X) for m in self.models])
