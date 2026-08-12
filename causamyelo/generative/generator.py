from __future__ import annotations
from dataclasses import replace
import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesRegressor
from .spec import GenerativeComponent, GenerativeProgram, COMPONENT_LIBRARY, program_features, ACTIONS, DOMAINS

OBJECTIVES=("expansion_gain","lineage_fidelity_gain","functional_fitness_gain")
BASELINE_FEATURES=("mpo_activity","redox_balance","xbp1s","chop","nrf2","ampk","mitochondrial_state","lipid_stress","resilience_index","lineage_fidelity")

class ProgramSurrogate:
    def __init__(self,seed=67): self.seed=seed; self.model=None; self.feature_columns=[]
    def _frame(self,programs,baselines):
        rows=[]
        for p,b in zip(programs,baselines):
            r=program_features(p); r.update({f"baseline__{k}":float(b[k]) for k in BASELINE_FEATURES}); rows.append(r)
        return pd.DataFrame(rows).fillna(0.0)
    def fit(self,programs,baselines,y:pd.DataFrame):
        X=self._frame(programs,baselines); self.feature_columns=sorted(X.columns); X=X.reindex(columns=self.feature_columns,fill_value=0)
        self.model=ExtraTreesRegressor(n_estimators=192,min_samples_leaf=2,max_features=.85,random_state=self.seed,n_jobs=1).fit(X,y[list(OBJECTIVES)])
        return self
    def predict(self,programs,baselines):
        X=self._frame(programs,baselines).reindex(columns=self.feature_columns,fill_value=0); return self.model.predict(X)

class GenerativeMetabolicClock:
    """Constrained evolutionary generator over UPR/redox/metabolic/cytokine sequences."""
    def __init__(self,surrogate:ProgramSurrogate,seed=71): self.surrogate=surrogate; self.rng=np.random.default_rng(seed); self.seed=seed; self.counter=0
    def _id(self,prefix="GEN"):
        self.counter+=1; return f"{prefix}-{self.counter:05d}"
    def random_program(self,generation=0,parent_id=None):
        comps=[]; chosen=[]
        # Require coverage of at least 3 domains and always permit cytokine timing as a design dimension.
        domains=list(self.rng.choice(DOMAINS,size=int(self.rng.integers(3,5)),replace=False))
        for d in domains:
            acts=[a for a,m in COMPONENT_LIBRARY.items() if m["domain"]==d]; a=str(self.rng.choice(acts)); chosen.append(a)
            if d=="cytokine": start=float(self.rng.choice([0,12,24,36])); duration=float(self.rng.choice([24,36,48,60])); schedule=str(self.rng.choice(["continuous","pulsed"],p=[.45,.55]))
            else: start=float(self.rng.choice([0,6,12,18])); duration=float(self.rng.choice([24,36,48,60,72])); schedule=str(self.rng.choice(["continuous","pulsed","sinusoidal"],p=[.35,.45,.20]))
            comps.append(GenerativeComponent(f"{a}-{len(comps)+1}",a,float(self.rng.uniform(.28,.72)),start,min(duration,72-start),schedule,float(self.rng.choice([12,24])),float(self.rng.choice([3,6])),float(self.rng.choice([0,1.5,3,6]))))
        # Up to one extra component, but do not duplicate action.
        if self.rng.random()<.45 and len(comps)<5:
            acts=[a for a in ACTIONS if a not in chosen]; a=str(self.rng.choice(acts)); d=COMPONENT_LIBRARY[a]["domain"]
            start=float(self.rng.choice([0,6,12,24,36])); comps.append(GenerativeComponent(f"{a}-{len(comps)+1}",a,float(self.rng.uniform(.25,.62)),start,float(min(self.rng.choice([24,36,48]),72-start)),str(self.rng.choice(["continuous","pulsed"])),12.,3.,float(self.rng.choice([0,3,6]))))
        return GenerativeProgram(self._id(),tuple(sorted(comps,key=lambda c:(c.start_h,c.action))),"generated",generation,parent_id)
    def mutate(self,p:GenerativeProgram,generation:int):
        comps=list(p.components); idx=int(self.rng.integers(len(comps))); c=comps[idx]
        what=str(self.rng.choice(["dose","start","schedule","action"]))
        if what=="dose": c=replace(c,dose=float(np.clip(c.dose+self.rng.normal(0,.09),.20,.80)))
        elif what=="start":
            s=float(np.clip(c.start_h+self.rng.choice([-12,-6,6,12]),0,48)); c=replace(c,start_h=s,duration_h=float(min(c.duration_h,72-s)))
        elif what=="schedule": c=replace(c,schedule_type=str(self.rng.choice(["continuous","pulsed","sinusoidal"])),phase_h=float(self.rng.choice([0,1.5,3,6])))
        else:
            acts=[a for a,m in COMPONENT_LIBRARY.items() if m["domain"]==c.meta["domain"] and a!=c.action]
            if acts: c=replace(c,action=str(self.rng.choice(acts)),component_id=f"MUT-{idx+1}")
        comps[idx]=c
        return GenerativeProgram(self._id(),tuple(sorted(comps,key=lambda x:(x.start_h,x.action))),"generated",generation,p.program_id)
    @staticmethod
    def _score(pred):
        # Soft maximin rewards simultaneous rather than one-objective gains.
        return np.min(pred/np.array([.12,.018,.030]),axis=1)+.20*np.mean(pred/np.array([.12,.018,.030]),axis=1)
    def generate(self,prospective_baselines:list[dict],population=120,generations=5,elite=24):
        pop=[self.random_program(0) for _ in range(population)]; archive=[]
        for gen in range(generations):
            means=[]
            for p in pop:
                ps=[p]*len(prospective_baselines); pred=self.surrogate.predict(ps,prospective_baselines); means.append(pred.mean(axis=0))
            means=np.asarray(means); scores=self._score(means)
            order=np.argsort(scores)[::-1]; keep=[pop[i] for i in order[:elite]]
            for rank,i in enumerate(order): archive.append((pop[i],means[i],float(scores[i]),gen,rank+1))
            if gen==generations-1: break
            pop=keep.copy()
            while len(pop)<population:
                parent=keep[int(self.rng.integers(len(keep)))]; pop.append(self.mutate(parent,gen+1))
        # Deduplicate by component signature and sort final archive by multiobjective score.
        seen=set(); unique=[]
        for p,m,s,g,r in sorted(archive,key=lambda x:x[2],reverse=True):
            sig=tuple((c.action,round(c.dose,3),c.start_h,c.duration_h,c.schedule_type,c.period_h,c.pulse_width_h,c.phase_h) for c in p.components)
            if sig not in seen: seen.add(sig); unique.append((p,m,s,g,r))
        return unique
