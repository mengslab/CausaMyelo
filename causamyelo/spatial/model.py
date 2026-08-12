from __future__ import annotations
from dataclasses import dataclass
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge

INTRINSIC_FEATURES=[
    "expansion","lineage_fidelity","differentiated_function","antigen_routing_score","resilience","manufacturing_fitness","inflammatory_liability","off_target_liability",
    "tumor_fraction","apc_fraction","tcell_fraction","stromal_fraction","vascular_fraction","mean_antigen","mean_oxygen","mean_lactate","mean_lipid","mean_chemokine"
]
SPATIAL_EXTRA_FEATURES=[
    "antigen_heterogeneity","oxygen_gradient_strength","lactate_gradient_strength","hypoxic_fraction","high_lactate_fraction","lipid_hotspot_fraction",
    "tumor_apc_contact","tumor_vascular_contact","stromal_barrier_index","antigen_apc_colocalization","chemokine_edge_alignment","edge_density_per_cell","mean_edge_distance",
    "vascular_accessibility","chemokine_alignment","stromal_barrier_effect","hypoxic_penalty","host_apc_interaction_potential"
]

@dataclass
class SpatialTumorPredictor:
    mode:str="spatial"
    seed:int=271
    alpha:float=0.025
    bootstrap_models:int=24
    def __post_init__(self):
        self.features=INTRINSIC_FEATURES if self.mode=="intrinsic" else INTRINSIC_FEATURES+SPATIAL_EXTRA_FEATURES
        self.model=Ridge(alpha=self.alpha)
        self.ensemble=[]
    def fit(self,df:pd.DataFrame,outcomes:list[str]):
        self.outcomes=list(outcomes); X=df[self.features].to_numpy(); y=df[self.outcomes].to_numpy(); self.model.fit(X,y)
        rng=np.random.default_rng(self.seed); self.ensemble=[]
        for b in range(self.bootstrap_models):
            idx=rng.integers(0,len(df),len(df)); m=Ridge(alpha=self.alpha*(1.0+0.10*(b%5))); m.fit(X[idx],y[idx]); self.ensemble.append(m)
        return self
    def predict(self,df:pd.DataFrame): return self.model.predict(df[self.features].to_numpy())
    def predict_frame(self,df:pd.DataFrame):
        p=self.predict(df); return pd.DataFrame(p,columns=[f"pred_{o}" for o in self.outcomes],index=df.index)
    def ensemble_uncertainty(self,df:pd.DataFrame):
        X=df[self.features].to_numpy(); preds=np.stack([m.predict(X) for m in self.ensemble],axis=0); return preds.mean(axis=0),preds.std(axis=0)
