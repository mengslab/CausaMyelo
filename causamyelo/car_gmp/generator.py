from __future__ import annotations
import json
import numpy as np
import pandas as pd
from dataclasses import replace
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from .spec import CARArchitecture, BINDERS, HINGES, TMS, SIGNALS, PROMOTERS
from .structure import LocalStructureProxy
from .adapters import LocalBinderFeatureAdapter

OUTCOMES=["manufacturing_fitness","differentiated_function"]
CAT=["binder","hinge","transmembrane","signaling","promoter","metabolic_program_id"]
NUM=["binder_emb_affinity","binder_emb_specificity","binder_emb_stability","binder_emb_developability","expression_scale","clock_resilience","clock_adaptive_upr","clock_terminal_upr","clock_mitochondrial_reserve","clock_lipid_stress","clock_coherence","donor_baseline_resilience","donor_baseline_mito","donor_stress_liability","fold_confidence","interface_confidence","steric_risk","aggregation_risk"]

class CARGMPSurrogate:
    def __init__(self,seed=91):
        prep=ColumnTransformer([("cat",OneHotEncoder(handle_unknown="ignore"),CAT),("num","passthrough",NUM)])
        model=ExtraTreesRegressor(n_estimators=140,min_samples_leaf=2,max_features=.82,random_state=seed,n_jobs=1)
        self.pipe=Pipeline([("prep",prep),("model",model)])
        self.structure=LocalStructureProxy(); self.binder_adapter=LocalBinderFeatureAdapter(); self.fitted=False
    def _frame(self,cars,donors,clock_map):
        rows=[]
        for car,d in zip(cars,donors):
            c=clock_map[car.metabolic_program_id]; st=self.structure.predict(car); be=self.binder_adapter.encode(car.binder).embedding
            rows.append({"binder":car.binder,"hinge":car.hinge,"transmembrane":car.transmembrane,"signaling":car.signaling,"promoter":car.promoter,"metabolic_program_id":car.metabolic_program_id,"binder_emb_affinity":be[0],"binder_emb_specificity":be[1],"binder_emb_stability":be[2],"binder_emb_developability":be[3],"expression_scale":car.expression_scale,
             "clock_resilience":c["resilience"],"clock_adaptive_upr":c["adaptive_upr"],"clock_terminal_upr":c["terminal_upr"],"clock_mitochondrial_reserve":c["mitochondrial_reserve"],"clock_lipid_stress":c["lipid_stress"],"clock_coherence":c["clock_coherence"],
             "donor_baseline_resilience":d["baseline_resilience"],"donor_baseline_mito":d["baseline_mito"],"donor_stress_liability":d["stress_liability"],"fold_confidence":st.fold_confidence,"interface_confidence":st.interface_confidence,"steric_risk":st.steric_risk,"aggregation_risk":st.aggregation_risk})
        return pd.DataFrame(rows)
    def fit(self,cars,donors,clock_map,y): self.pipe.fit(self._frame(cars,donors,clock_map),np.asarray(y)); self.fitted=True; return self
    def predict(self,cars,donors,clock_map): return self.pipe.predict(self._frame(cars,donors,clock_map))

class GenerativeCARGMP:
    def __init__(self,surrogate:CARGMPSurrogate,clock_map:dict,seed=97): self.surrogate=surrogate; self.clock_map=clock_map; self.rng=np.random.default_rng(seed); self.counter=0
    def _id(self): self.counter+=1; return f"CAR-GEN-{self.counter:05d}"
    def random(self,generation=0,parent_id=None):
        return CARArchitecture(self._id(),str(self.rng.choice(list(BINDERS))),str(self.rng.choice(list(HINGES))),str(self.rng.choice(list(TMS))),str(self.rng.choice(list(SIGNALS))),str(self.rng.choice(list(PROMOTERS))),float(self.rng.uniform(.62,1.03)),str(self.rng.choice(list(self.clock_map))),"generated",generation,parent_id)
    def mutate(self,c,generation):
        field=str(self.rng.choice(["binder","hinge","transmembrane","signaling","promoter","expression_scale","metabolic_program_id"])); kw={"car_id":self._id(),"generation":generation,"parent_id":c.car_id}
        if field=="expression_scale": kw[field]=float(np.clip(c.expression_scale+self.rng.normal(0,.08),.55,1.08))
        else:
            lib={"binder":BINDERS,"hinge":HINGES,"transmembrane":TMS,"signaling":SIGNALS,"promoter":PROMOTERS,"metabolic_program_id":self.clock_map}[field]
            opts=[x for x in lib if x!=getattr(c,field)]; kw[field]=str(self.rng.choice(opts))
        return replace(c,**kw)
    @staticmethod
    def _score(pred):
        # balanced maximin objective: manufacturing and differentiated-cell function must both improve
        return np.min((pred-.56)/np.array([.10,.10]),axis=1)+.22*np.mean((pred-.56)/np.array([.10,.10]),axis=1)
    def search(self,prospective_donors,population=150,generations=5,elite=30):
        pop=[self.random() for _ in range(population)]; archive=[]
        for g in range(generations):
            means=[]
            for car in pop:
                pred=self.surrogate.predict([car]*len(prospective_donors),prospective_donors,self.clock_map).mean(axis=0); means.append(pred)
            means=np.asarray(means); scores=self._score(means); order=np.argsort(scores)[::-1]
            keep=[pop[i] for i in order[:elite]]
            for rank,i in enumerate(order): archive.append((pop[i],means[i],float(scores[i]),g,rank+1))
            if g==generations-1: break
            pop=keep.copy()
            while len(pop)<population: pop.append(self.mutate(keep[int(self.rng.integers(len(keep)))],g+1))
        seen=set(); unique=[]
        for x in sorted(archive,key=lambda z:z[2],reverse=True):
            c=x[0]; sig=(c.binder,c.hinge,c.transmembrane,c.signaling,c.promoter,round(c.expression_scale,3),c.metabolic_program_id)
            if sig not in seen: seen.add(sig); unique.append(x)
        return unique
