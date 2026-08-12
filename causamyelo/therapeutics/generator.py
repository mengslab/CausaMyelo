from __future__ import annotations
import numpy as np
import pandas as pd
from dataclasses import replace
from sklearn.ensemble import ExtraTreesRegressor
from .spec import GenerativeTherapeuticDesign, TherapeuticComponent, TARGET_AXES, SMALL_MOLECULE_SCAFFOLDS, PROTEIN_FORMATS, REGULATORY_ARCHITECTURES, SCHEDULE_TYPES
from .filters import TherapeuticManufacturabilityFilter
from .oracle import OUTCOMES

TARGETS=list(TARGET_AXES)
FEATURES=[
    "component_count","small_molecule_count","protein_count","regulatory_count","mean_strength","mean_start_h","late_fraction","structured_fraction","period12_fraction","period24_fraction",
    "molecular_property_score","synthesizability_score","protein_interface_score","protein_manufacturability_score","regulatory_specificity_score","regulatory_manufacturability_score","schedule_feasibility_score","combination_complexity_score","aggregate_manufacturability","aggregate_property_score","max_component_liability",
    "parent_pred_routing","parent_pred_host","parent_pred_cross","parent_pred_tcell","parent_pred_inflammation","parent_pred_offtarget",
    "clock_resilience","clock_adaptive_upr","clock_terminal_upr","clock_mitochondrial_reserve","clock_lipid_stress","clock_coherence",
    "donor_baseline_resilience","donor_baseline_mito","donor_stress_liability","host_innate_receptivity","host_apc_health","host_tcell_receptivity","off_target_susceptibility","inflammation_susceptibility",
] + [f"axis_{a}" for a in TARGETS]

class TherapeuticsSurrogate:
    def __init__(self,parents,clocks,seed=191):
        self.parents=parents; self.clocks=clocks; self.filter=TherapeuticManufacturabilityFilter(); self.model=ExtraTreesRegressor(n_estimators=180,min_samples_leaf=2,max_features=.82,random_state=seed,n_jobs=1)
    def featurize_one(self,d,donor):
        q=self.filter.evaluate(d); parent=self.parents[d.parent_car_fc_id]; pred=parent["predicted"]; clock=self.clocks[d.metabolic_program_id]
        comps=list(d.components); n=max(1,len(comps)); axis={a:0.0 for a in TARGETS}
        for c in comps:
            s=1 if TARGET_AXES[c.target_axis]["beneficial_direction"]==c.direction else -1
            axis[c.target_axis]+=s*c.strength
        row={
            "component_count":len(comps),"small_molecule_count":sum(c.modality=="small_molecule" for c in comps),"protein_count":sum(c.modality=="protein" for c in comps),"regulatory_count":sum(c.modality=="regulatory_element" for c in comps),
            "mean_strength":float(np.mean([c.strength for c in comps])) if comps else 0,"mean_start_h":float(np.mean([c.start_h for c in comps])) if comps else 0,"late_fraction":sum(c.start_h>=24 for c in comps)/n,"structured_fraction":sum(c.schedule_type!="continuous" for c in comps)/n,"period12_fraction":sum(c.period_h==12 for c in comps)/n,"period24_fraction":sum(c.period_h==24 for c in comps)/n,
            **{k:getattr(q,k) for k in ["molecular_property_score","synthesizability_score","protein_interface_score","protein_manufacturability_score","regulatory_specificity_score","regulatory_manufacturability_score","schedule_feasibility_score","combination_complexity_score","aggregate_manufacturability","aggregate_property_score","max_component_liability"]},
            "parent_pred_routing":pred["antigen_routing_score"],"parent_pred_host":pred["host_phagocyte_recruitment"],"parent_pred_cross":pred["cross_presentation"],"parent_pred_tcell":pred["endogenous_tcell_activation"],"parent_pred_inflammation":pred["inflammatory_liability"],"parent_pred_offtarget":pred["off_target_liability"],
            "clock_resilience":clock["resilience"],"clock_adaptive_upr":clock["adaptive_upr"],"clock_terminal_upr":clock["terminal_upr"],"clock_mitochondrial_reserve":clock["mitochondrial_reserve"],"clock_lipid_stress":clock["lipid_stress"],"clock_coherence":clock["clock_coherence"],
            "donor_baseline_resilience":donor["baseline_resilience"],"donor_baseline_mito":donor["baseline_mito"],"donor_stress_liability":donor["stress_liability"],"host_innate_receptivity":donor["host_innate_receptivity"],"host_apc_health":donor["host_apc_health"],"host_tcell_receptivity":donor["host_tcell_receptivity"],"off_target_susceptibility":donor["off_target_susceptibility"],"inflammation_susceptibility":donor["inflammation_susceptibility"],
            **{f"axis_{a}":axis[a] for a in TARGETS}
        }
        return row
    def frame(self,designs,donors): return pd.DataFrame([self.featurize_one(d,x) for d,x in zip(designs,donors)])[FEATURES]
    def fit(self,designs,donors,y): self.model.fit(self.frame(designs,donors),np.asarray(y)); return self
    def predict(self,designs,donors): return self.model.predict(self.frame(designs,donors))

class GenerativeTherapeutics:
    def __init__(self,surrogate,parents,clocks,seed=199): self.s=surrogate; self.parents=parents; self.clocks=clocks; self.rng=np.random.default_rng(seed); self.n=0; self.filter=TherapeuticManufacturabilityFilter()
    def _id(self): self.n+=1; return f"THER-GEN-{self.n:05d}"
    def _component(self,i=None):
        modality=str(self.rng.choice(["small_molecule","protein","regulatory_element"],p=[.45,.28,.27])); variant=str(self.rng.choice(list(SMALL_MOLECULE_SCAFFOLDS if modality=="small_molecule" else PROTEIN_FORMATS if modality=="protein" else REGULATORY_ARCHITECTURES)))
        target=str(self.rng.choice(TARGETS)); beneficial=TARGET_AXES[target]["beneficial_direction"]; direction=beneficial if self.rng.random()<.68 else ("activate" if beneficial=="inhibit" else "inhibit")
        sched=str(self.rng.choice(SCHEDULE_TYPES,p=[.48,.34,.18])); start=float(self.rng.choice([0,6,12,18,24,36])); duration=float(self.rng.choice([12,18,24,36,48,60,72])); period=None; width=None; phase=None
        if sched!="continuous": period=float(self.rng.choice([12,24])); phase=float(self.rng.choice([0,3,6,9,12])); width=float(self.rng.choice([3,6,9])) if sched=="pulsed" else None
        return TherapeuticComponent(f"TC-{self.n+1:05d}-{i or 0}",modality,variant,target,direction,float(self.rng.uniform(.45,1.03)),start,duration,sched,period,width,phase)
    def random(self,generation=0,parent_id=None):
        parent=str(self.rng.choice(list(self.parents))); clock=str(self.rng.choice(list(self.clocks))); k=int(self.rng.choice([1,2,3],p=[.28,.48,.24])); comps=tuple(self._component(i) for i in range(k)); return GenerativeTherapeuticDesign(self._id(),parent,clock,comps,"generated",generation,parent_id)
    def mutate(self,d,generation):
        comps=list(d.components); action=str(self.rng.choice(["component","schedule","strength","add_remove","parent","clock"]))
        if action=="component": comps[int(self.rng.integers(len(comps)))] = self._component(int(self.rng.integers(99)))
        elif action=="schedule":
            i=int(self.rng.integers(len(comps))); c=comps[i]; sched=str(self.rng.choice(SCHEDULE_TYPES)); period=None if sched=="continuous" else float(self.rng.choice([12,24])); width=float(self.rng.choice([3,6,9])) if sched=="pulsed" else None; phase=None if sched=="continuous" else float(self.rng.choice([0,3,6,9,12])); comps[i]=replace(c,start_h=float(self.rng.choice([0,6,12,18,24,36])),duration_h=float(self.rng.choice([12,18,24,36,48,60,72])),schedule_type=sched,period_h=period,pulse_width_h=width,phase_h=phase)
        elif action=="strength":
            i=int(self.rng.integers(len(comps))); c=comps[i]; comps[i]=replace(c,strength=float(np.clip(c.strength+self.rng.normal(0,.10),.35,1.08)))
        elif action=="add_remove":
            if len(comps)<3 and (len(comps)==1 or self.rng.random()<.62): comps.append(self._component(len(comps)))
            elif len(comps)>1: comps.pop(int(self.rng.integers(len(comps))))
        parent=d.parent_car_fc_id; clock=d.metabolic_program_id
        if action=="parent": parent=str(self.rng.choice([x for x in self.parents if x!=parent]))
        if action=="clock": clock=str(self.rng.choice([x for x in self.clocks if x!=clock]))
        return GenerativeTherapeuticDesign(self._id(),parent,clock,tuple(comps),"generated",generation,d.therapy_id)
    @staticmethod
    def _score(p,qualities):
        # Whole-cell state reward; molecular/property scores are not efficacy terms.
        exp=p[:,0]; lin=p[:,1]; fun=p[:,2]; route=p[:,3]; res=p[:,4]; man=p[:,5]; infl=p[:,6]; off=p[:,7]
        balance=np.minimum.reduce([exp,lin,fun,res]); safety=np.maximum(infl-.34,0)*5.5+np.maximum(off-.25,0)*6.0
        filter_pen=np.array([0 if q.filter_passed else 2.5 for q in qualities])
        return .26*exp+.24*lin+.34*fun+.24*route+.25*res+.16*man+.22*balance-safety-filter_pen

    def property_only_pool(self, n=600):
        """Generate an independent property-only comparator pool.

        This pool intentionally does *not* use the whole-cell surrogate, causal target
        benefit direction, or therapeutic-state score. Targets and directions are
        sampled agnostically; molecular/protein/regulatory variants are biased only
        toward their local property/manufacturability descriptors. Candidate selection
        downstream is by aggregate property score after the same feasibility filters.
        """
        out=[]
        # Property-biased variant probabilities use only local descriptor tables.
        sm_ids=list(SMALL_MOLECULE_SCAFFOLDS)
        sm_w=np.array([SMALL_MOLECULE_SCAFFOLDS[x]["property"] for x in sm_ids],float); sm_w/=sm_w.sum()
        pr_ids=list(PROTEIN_FORMATS)
        pr_w=np.array([PROTEIN_FORMATS[x]["interface"] for x in pr_ids],float); pr_w/=pr_w.sum()
        rg_ids=list(REGULATORY_ARCHITECTURES)
        rg_w=np.array([REGULATORY_ARCHITECTURES[x]["specificity"] for x in rg_ids],float); rg_w/=rg_w.sum()
        for i in range(n):
            parent=str(self.rng.choice(list(self.parents)))
            clock=str(self.rng.choice(list(self.clocks)))
            k=int(self.rng.choice([1,2,3],p=[.44,.40,.16]))
            comps=[]
            for j in range(k):
                modality=str(self.rng.choice(["small_molecule","protein","regulatory_element"],p=[.42,.30,.28]))
                if modality=="small_molecule": variant=str(self.rng.choice(sm_ids,p=sm_w))
                elif modality=="protein": variant=str(self.rng.choice(pr_ids,p=pr_w))
                else: variant=str(self.rng.choice(rg_ids,p=rg_w))
                target=str(self.rng.choice(TARGETS))
                # Crucially, no TARGET_AXES beneficial-direction lookup here.
                direction=str(self.rng.choice(["activate","inhibit"]))
                sched=str(self.rng.choice(SCHEDULE_TYPES,p=[.58,.27,.15]))
                start=float(self.rng.choice([0,6,12,18,24,36])); duration=float(self.rng.choice([12,18,24,36,48,60,72]))
                period=None; width=None; phase=None
                if sched!="continuous":
                    period=float(self.rng.choice([12,24])); phase=float(self.rng.choice([0,3,6,9,12])); width=float(self.rng.choice([3,6,9])) if sched=="pulsed" else None
                comps.append(TherapeuticComponent(f"TPC-{i:05d}-{j}",modality,variant,target,direction,float(self.rng.uniform(.35,1.05)),start,duration,sched,period,width,phase))
            out.append(GenerativeTherapeuticDesign(f"THER-PROP-{i:05d}",parent,clock,tuple(comps),"property_only",0,None))
        return out

    def search(self,donors,population=150,generations=5,elite=30):
        pop=[self.random() for _ in range(population)]; archive=[]
        for g in range(generations):
            means=[]; qs=[]
            for d in pop:
                means.append(self.s.predict([d]*len(donors),donors).mean(axis=0)); qs.append(self.filter.evaluate(d))
            means=np.asarray(means); score=self._score(means,qs); order=np.argsort(score)[::-1]
            for rank,idx in enumerate(order): archive.append((pop[idx],means[idx],float(score[idx]),g,rank,qs[idx]))
            elites=[pop[i] for i in order[:elite]]; new=list(elites)
            while len(new)<population: new.append(self.mutate(elites[int(self.rng.integers(len(elites)))],g+1))
            pop=new
        archive.sort(key=lambda x:x[2],reverse=True); return archive
