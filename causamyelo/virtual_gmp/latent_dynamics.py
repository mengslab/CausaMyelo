from __future__ import annotations
from dataclasses import dataclass
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.ensemble import ExtraTreesRegressor
import joblib

@dataclass
class VirtualGMPConfig:
    latent_dim:int=16
    n_estimators:int=96
    min_samples_leaf:int=2
    random_state:int=31

class DynamicVirtualGMP:
    """Irregular-time latent-state model with an auditable outcome-rate readout.

    The model learns dz/dt in a PCA latent state and, for key phenotypes, a parallel rate
    readout from the same latent/intervention context. The readout prevents a low-dimensional
    decoder from discarding clinically relevant phenotype variance while preserving a single
    latent state as the engine of counterfactual rollout.
    """
    def __init__(self,state_columns:list[str],donor_latent_columns:list[str],config:VirtualGMPConfig|None=None):
        self.state_columns=list(state_columns); self.donor_latent_columns=list(donor_latent_columns)
        self.config=config or VirtualGMPConfig(); self.scaler=StandardScaler(); self.pca=None; self.transition=None
        self.key_outputs=[c for c in ["expansion_fold","differentiation_score","resilience_index","lineage_fidelity","terminal_upr"] if c in self.state_columns]
        self.output_head=None

    def fit_state_encoder(self,state_df:pd.DataFrame):
        X=state_df[self.state_columns].astype(float).fillna(state_df[self.state_columns].median())
        XS=self.scaler.fit_transform(X)
        n=max(2,min(self.config.latent_dim,XS.shape[1],XS.shape[0]-1))
        self.pca=PCA(n_components=n,random_state=self.config.random_state).fit(XS)
        return self

    def encode(self,df:pd.DataFrame)->np.ndarray:
        X=df[self.state_columns].astype(float).fillna(0.0)
        return self.pca.transform(self.scaler.transform(X))

    def decode(self,Z:np.ndarray)->np.ndarray:
        arr=self.pca.inverse_transform(np.asarray(Z))
        # use DataFrame to preserve scaler feature-name contract and avoid warning noise
        return self.scaler.inverse_transform(pd.DataFrame(arr,columns=self.state_columns))

    def _transition_features(self,z,dt,t,mpo,xbp1,donor_latent,meta=None):
        t=np.asarray(t,float); dt=np.asarray(dt,float); n=len(t)
        clocks=np.c_[np.sin(2*np.pi*t/12),np.cos(2*np.pi*t/12),np.sin(2*np.pi*t/24),np.cos(2*np.pi*t/24)]
        if meta is None: meta=np.zeros((n,6),dtype=float)
        return np.c_[z,dt,mpo,xbp1,clocks,meta,donor_latent]

    def _meta_from_pairs(self,pairs:pd.DataFrame)->np.ndarray:
        cols=["mpo_pulsed_flag","xbp1_pulsed_flag","mpo_continuous_flag","xbp1_continuous_flag","cum_mpo_exposure","cum_xbp1_exposure"]
        return pairs[cols].to_numpy(float)

    def fit_transition(self,pairs:pd.DataFrame):
        z0=self.encode(pairs)
        next_df=pd.DataFrame({c:pairs[f"next__{c}"].to_numpy() for c in self.state_columns})
        z1=self.encode(next_df)
        dt=np.maximum(pairs["delta_t_h"].to_numpy(float),1e-6)
        rate=(z1-z0)/dt[:,None]
        dlat=pairs[self.donor_latent_columns].to_numpy(float) if self.donor_latent_columns else np.empty((len(pairs),0))
        F=self._transition_features(z0,dt,pairs["time_h"],pairs["schedule_mpo_input"],pairs["schedule_xbp1_input"],dlat,self._meta_from_pairs(pairs))
        self.transition=ExtraTreesRegressor(n_estimators=self.config.n_estimators,min_samples_leaf=self.config.min_samples_leaf,max_features=.9,n_jobs=1,random_state=self.config.random_state).fit(F,rate)
        Y=[]
        for c in self.key_outputs:
            cur=pairs[c].to_numpy(float); nxt=pairs[f"next__{c}"].to_numpy(float)
            if c=="expansion_fold": Y.append(np.log(np.maximum(nxt,1e-8)/np.maximum(cur,1e-8))/dt)
            else: Y.append((nxt-cur)/dt)
        self.output_head=ExtraTreesRegressor(n_estimators=max(64,self.config.n_estimators),min_samples_leaf=self.config.min_samples_leaf,max_features=.95,n_jobs=1,random_state=self.config.random_state+1).fit(F,np.column_stack(Y))
        return self

    def _apply_key_rates(self,current:np.ndarray,rates:np.ndarray,dt:np.ndarray,pred_state:np.ndarray)->np.ndarray:
        out=pred_state.copy(); dt=np.asarray(dt,dtype=float).reshape(-1)
        for j,c in enumerate(self.key_outputs):
            idx=self.state_columns.index(c)
            if c=="expansion_fold": out[:,idx]=current[:,idx]*np.exp(np.clip(rates[:,j]*dt,-.2,.25))
            else: out[:,idx]=current[:,idx]+rates[:,j]*dt
        return out

    def predict_next(self,pairs:pd.DataFrame)->pd.DataFrame:
        z0=self.encode(pairs); dt=np.maximum(pairs["delta_t_h"].to_numpy(float),1e-6)
        dlat=pairs[self.donor_latent_columns].to_numpy(float) if self.donor_latent_columns else np.empty((len(pairs),0))
        F=self._transition_features(z0,dt,pairs["time_h"],pairs["schedule_mpo_input"],pairs["schedule_xbp1_input"],dlat,self._meta_from_pairs(pairs))
        z1=z0+self.transition.predict(F)*dt[:,None]
        X1=self.decode(z1)
        cur=pairs[self.state_columns].to_numpy(float); X1=self._apply_key_rates(cur,self.output_head.predict(F),dt,X1)
        out=pairs[["donor_id","condition","time_h","next_time_h","delta_t_h"]].copy()
        for j,c in enumerate(self.state_columns): out[f"pred__{c}"]=X1[:,j]
        return out

    def rollout(self,initial:dict,donor_latent:dict,times:list[float],schedule_fn,condition:str="control")->pd.DataFrame:
        if len(times)<2: raise ValueError("rollout needs >=2 times")
        cur=np.array([[float(initial[c]) for c in self.state_columns]],dtype=float)
        z=self.pca.transform(self.scaler.transform(pd.DataFrame(cur,columns=self.state_columns)))[0]
        dlat=np.array([[float(donor_latent[c]) for c in self.donor_latent_columns]],dtype=float) if self.donor_latent_columns else np.empty((1,0))
        mpo_p=float("MPOi_pulsed" in condition or condition=="MPOi_XBP1_phase_pulsed")
        xbp_p=float("XBP1_pulsed" in condition or condition=="MPOi_XBP1_phase_pulsed")
        mpo_c=float(condition=="MPOi_continuous"); xbp_c=float(condition=="XBP1_continuous")
        cum_mpo=cum_xbp=0.0; rows=[]
        for i,t in enumerate(times):
            x=self.decode(z.reshape(1,-1))[0]
            # cur contains corrected key outputs; keep them authoritative in report row
            for c in self.key_outputs: x[self.state_columns.index(c)]=cur[0,self.state_columns.index(c)]
            row={"time_h":float(t)}; row.update({c:float(x[j]) for j,c in enumerate(self.state_columns)}); rows.append(row)
            if i==len(times)-1: break
            dt=float(times[i+1]-t); mpo0,xbp10=schedule_fn(float(t)); mpo1,xbp11=schedule_fn(float(times[i+1])); mpo=(mpo0+mpo1)/2; xbp1=(xbp10+xbp11)/2
            meta=np.array([[mpo_p,xbp_p,mpo_c,xbp_c,cum_mpo,cum_xbp]],float)
            F=self._transition_features(z.reshape(1,-1),np.array([dt]),np.array([t]),np.array([mpo]),np.array([xbp1]),dlat,meta)
            z1=z+self.transition.predict(F)[0]*dt
            x1=self.decode(z1.reshape(1,-1))
            x1=self._apply_key_rates(cur,self.output_head.predict(F),np.array([dt]),x1)
            cur=x1
            z=self.pca.transform(self.scaler.transform(pd.DataFrame(cur,columns=self.state_columns)))[0]
            cum_mpo+=mpo*dt; cum_xbp+=xbp1*dt
        return pd.DataFrame(rows)

    def save(self,path): joblib.dump(self,path)
    @classmethod
    def load(cls,path): return joblib.load(path)
