from __future__ import annotations
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA


class DonorLatentEncoder:
    """Encode a donor from early control-state observations, never from donor identity."""
    def __init__(self,n_components:int=3,baseline_h:float=6.0,random_state:int=31):
        self.n_components=n_components; self.baseline_h=baseline_h; self.random_state=random_state
        self.scaler=StandardScaler(); self.pca=None; self.columns=[]

    def _profiles(self,df:pd.DataFrame,donors:list[str]|None=None)->pd.DataFrame:
        x=df[(df["condition"]=="control") & (df["time_h"]<=self.baseline_h)].copy()
        if donors is not None: x=x[x["donor_id"].isin(donors)]
        if x.empty: raise ValueError("No early control observations available for donor latent encoding")
        numeric=[c for c in self.columns if c in x.columns]
        prof=x.groupby("donor_id",as_index=False)[numeric].mean()
        return prof

    def fit(self,df:pd.DataFrame,donors:list[str],columns:list[str]):
        self.columns=list(columns)
        prof=self._profiles(df,donors)
        X=self.scaler.fit_transform(prof[self.columns].fillna(prof[self.columns].median()))
        n=max(1,min(self.n_components,X.shape[0]-1,X.shape[1]))
        self.pca=PCA(n_components=n,random_state=self.random_state).fit(X)
        return self

    def transform(self,df:pd.DataFrame,donors:list[str]|None=None)->pd.DataFrame:
        if self.pca is None: raise RuntimeError("DonorLatentEncoder is not fit")
        prof=self._profiles(df,donors)
        X=self.scaler.transform(prof[self.columns].fillna(0.0))
        Z=self.pca.transform(X)
        out=prof[["donor_id"]].copy()
        for j in range(Z.shape[1]): out[f"donor_z{j}"]=Z[:,j]
        return out
