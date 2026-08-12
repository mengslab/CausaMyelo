from __future__ import annotations
import numpy as np
import pandas as pd
from dataclasses import replace
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.pipeline import Pipeline
from causamyelo.car_gmp.spec import CARArchitecture, BINDERS, HINGES, TMS, SIGNALS, PROMOTERS
from causamyelo.car_gmp.structure import LocalStructureProxy
from .spec import CARFcArchitecture, FC_ARCHITECTURES, LINKERS, GLYCO_STATES, PERSISTENCE_PROGRAMS
from .models import LocalFcRInteractionModel

OUT=["direct_phagocytosis","host_phagocyte_recruitment","antigen_acquisition","cross_presentation","endogenous_tcell_activation","persistence_score","inflammatory_liability","off_target_liability","antigen_routing_score"]
CAT=["binder","hinge","transmembrane","signaling","promoter","metabolic_program_id","fc_architecture","fc_linker","glyco_state","persistence_program"]
NUM=["expression_scale","receptor_density","clock_resilience","clock_adaptive_upr","clock_terminal_upr","clock_mitochondrial_reserve","clock_lipid_stress","clock_coherence","donor_baseline_resilience","donor_baseline_mito","donor_stress_liability","host_innate_receptivity","host_apc_health","host_tcell_receptivity","off_target_susceptibility","inflammation_susceptibility","fold_confidence","interface_confidence","steric_risk","aggregation_risk","fcr_activating","fcr_inhibitory","fcr_ratio","fcr_host_engagement","fcr_apc_capture"]

class CARFcSurrogate:
    def __init__(self,seed=137):
        prep=ColumnTransformer([("cat",OneHotEncoder(handle_unknown="ignore"),CAT),("num","passthrough",NUM)])
        self.pipe=Pipeline([("prep",prep),("model",ExtraTreesRegressor(n_estimators=160,min_samples_leaf=2,max_features=.84,random_state=seed,n_jobs=1))])
        self.struct=LocalStructureProxy(); self.fcr=LocalFcRInteractionModel()
    def _frame(self,designs,donors,clocks):
        rows=[]
        for d,donor in zip(designs,donors):
            c=d.car; clk=clocks[c.metabolic_program_id]; st=self.struct.predict(c); fr=self.fcr.predict(d,donor)
            rows.append({"binder":c.binder,"hinge":c.hinge,"transmembrane":c.transmembrane,"signaling":c.signaling,"promoter":c.promoter,"metabolic_program_id":c.metabolic_program_id,"fc_architecture":d.fc_architecture,"fc_linker":d.fc_linker,"glyco_state":d.glyco_state,"persistence_program":d.persistence_program,"expression_scale":c.expression_scale,"receptor_density":d.receptor_density,
                "clock_resilience":clk["resilience"],"clock_adaptive_upr":clk["adaptive_upr"],"clock_terminal_upr":clk["terminal_upr"],"clock_mitochondrial_reserve":clk["mitochondrial_reserve"],"clock_lipid_stress":clk["lipid_stress"],"clock_coherence":clk["clock_coherence"],
                "donor_baseline_resilience":donor["baseline_resilience"],"donor_baseline_mito":donor["baseline_mito"],"donor_stress_liability":donor["stress_liability"],"host_innate_receptivity":donor["host_innate_receptivity"],"host_apc_health":donor["host_apc_health"],"host_tcell_receptivity":donor["host_tcell_receptivity"],"off_target_susceptibility":donor["off_target_susceptibility"],"inflammation_susceptibility":donor["inflammation_susceptibility"],
                "fold_confidence":st.fold_confidence,"interface_confidence":st.interface_confidence,"steric_risk":st.steric_risk,"aggregation_risk":st.aggregation_risk,"fcr_activating":fr.activating_score,"fcr_inhibitory":fr.inhibitory_score,"fcr_ratio":fr.activating_inhibitory_ratio,"fcr_host_engagement":fr.host_phagocyte_engagement,"fcr_apc_capture":fr.apc_capture_potential})
        return pd.DataFrame(rows)
    def fit(self,designs,donors,clocks,y): self.pipe.fit(self._frame(designs,donors,clocks),np.asarray(y)); return self
    def predict(self,designs,donors,clocks): return self.pipe.predict(self._frame(designs,donors,clocks))

class GenerativeCARFc:
    def __init__(self,surrogate,clocks,seed=149): self.s=surrogate; self.clocks=clocks; self.rng=np.random.default_rng(seed); self.n=0
    def _id(self): self.n+=1; return f"CARFC-GEN-{self.n:05d}"
    def random(self,generation=0,parent_id=None):
        car=CARArchitecture(f"CAR-{self.n+1:05d}",str(self.rng.choice(list(BINDERS))),str(self.rng.choice(list(HINGES))),str(self.rng.choice(list(TMS))),str(self.rng.choice(list(SIGNALS))),str(self.rng.choice(list(PROMOTERS))),float(self.rng.uniform(.60,1.02)),str(self.rng.choice(list(self.clocks))),"generated",generation,parent_id)
        return CARFcArchitecture(self._id(),car,str(self.rng.choice(list(FC_ARCHITECTURES))),str(self.rng.choice(list(LINKERS))),str(self.rng.choice(list(GLYCO_STATES))),float(self.rng.uniform(.48,.92)),str(self.rng.choice(list(PERSISTENCE_PROGRAMS))),"generated",generation,parent_id)
    def mutate(self,d,generation):
        field=str(self.rng.choice(["binder","hinge","transmembrane","signaling","promoter","expression_scale","metabolic_program_id","fc_architecture","fc_linker","glyco_state","receptor_density","persistence_program"]))
        car=d.car; kwargs={"car_fc_id":self._id(),"generation":generation,"parent_id":d.car_fc_id}; ckw={"car_id":f"CAR-{self.n:05d}","generation":generation,"parent_id":car.car_id}
        if field in {"binder","hinge","transmembrane","signaling","promoter","metabolic_program_id"}:
            lib={"binder":BINDERS,"hinge":HINGES,"transmembrane":TMS,"signaling":SIGNALS,"promoter":PROMOTERS,"metabolic_program_id":self.clocks}[field]; opts=[x for x in lib if x!=getattr(car,field)]; ckw[field]=str(self.rng.choice(opts)); kwargs["car"]=replace(car,**ckw)
        elif field=="expression_scale": ckw[field]=float(np.clip(car.expression_scale+self.rng.normal(0,.07),.55,1.08)); kwargs["car"]=replace(car,**ckw)
        elif field=="receptor_density": kwargs[field]=float(np.clip(d.receptor_density+self.rng.normal(0,.08),.40,1.0))
        else:
            lib={"fc_architecture":FC_ARCHITECTURES,"fc_linker":LINKERS,"glyco_state":GLYCO_STATES,"persistence_program":PERSISTENCE_PROGRAMS}[field]; opts=[x for x in lib if x!=getattr(d,field)]; kwargs[field]=str(self.rng.choice(opts))
        return replace(d,**kwargs)
    @staticmethod
    def _score(p):
        routing=p[:,8]; host=np.mean(p[:,1:5],axis=1); infl=p[:,6]; off=p[:,7]; pers=p[:,5]
        safety_pen=np.maximum(infl-.34,0)*5.5+np.maximum(off-.24,0)*6.0
        return 1.7*routing+.75*host+.22*pers-safety_pen
    def search(self,donors,population=160,generations=5,elite=32):
        pop=[self.random() for _ in range(population)]; archive=[]
        for g in range(generations):
            means=[]
            for d in pop: means.append(self.s.predict([d]*len(donors),donors,self.clocks).mean(axis=0))
            means=np.asarray(means); score=self._score(means); order=np.argsort(score)[::-1]; keep=[pop[i] for i in order[:elite]]
            for rank,i in enumerate(order): archive.append((pop[i],means[i],float(score[i]),g,rank+1))
            if g==generations-1: break
            pop=keep.copy()
            while len(pop)<population: pop.append(self.mutate(keep[int(self.rng.integers(len(keep)))],g+1))
        seen=set(); out=[]
        for x in sorted(archive,key=lambda z:z[2],reverse=True):
            d=x[0]; c=d.car; sig=(c.binder,c.hinge,c.transmembrane,c.signaling,c.promoter,round(c.expression_scale,3),c.metabolic_program_id,d.fc_architecture,d.fc_linker,d.glyco_state,round(d.receptor_density,3),d.persistence_program)
            if sig not in seen: seen.add(sig); out.append(x)
        return out
