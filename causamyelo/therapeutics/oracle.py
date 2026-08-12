from __future__ import annotations
import hashlib, math
import numpy as np
from causamyelo.car_gmp.oracle import SyntheticCARGMPOracle
from causamyelo.car_fc.oracle import SyntheticCARFcOracle
from .spec import GenerativeTherapeuticDesign, TARGET_AXES
from .filters import TherapeuticManufacturabilityFilter

OUTCOMES=["expansion","lineage_fidelity","differentiated_function","antigen_routing_score","resilience","manufacturing_fitness","inflammatory_liability","off_target_liability","therapeutic_state_score"]

BASE_EFFECTS={
    "MPO_REDOX":              np.array([.030,.006,.014,.004,.030,.014,-.008,-.002]),
    "IRE1A_XBP1":            np.array([.018,.012,.035,.012,.042,.010,.004,.002]),
    "PERK_ATF4_CHOP":        np.array([.026,.008,.020,.004,.025,.012,-.006,-.002]),
    "NRF2":                  np.array([.012,.006,.023,.004,.035,.010,-.016,-.006]),
    "AMPK":                  np.array([.015,.008,.028,.007,.026,.012,-.006,-.003]),
    "MTOR":                  np.array([.020,.007,.018,.003,.018,.008,-.003,-.002]),
    "MITO_QC":               np.array([.012,.007,.032,.008,.040,.013,-.005,-.003]),
    "LIPID_HOMEOSTASIS":     np.array([.008,.008,.024,.007,.026,.010,-.008,-.004]),
    "MYELOID_DIFFERENTIATION":np.array([-.018,.018,.040,.022,.004,-.006,.003,.002]),
    "SAFETY_GATE":           np.array([.002,.006,.008,-.002,.006,.002,-.032,-.038]),
}

class SyntheticTherapeuticsOracle:
    """Independent deterministic synthetic whole-cell therapeutic-state oracle.

    It uses abstract design descriptors only. It is not a chemistry, protein, regulatory,
    biological-efficacy, or safety predictor.
    """
    def __init__(self,seed=181):
        self.seed=seed; self.cargmp=SyntheticCARGMPOracle(seed+3); self.carfc=SyntheticCARFcOracle(seed+5); self.filter=TherapeuticManufacturabilityFilter()
    def base_state(self,parent,donor,clock):
        cg=self.cargmp.evaluate(parent.car,donor,clock); cf=self.carfc.evaluate(parent,donor,clock)
        expansion=float(np.clip(.38+.28*cg["manufacturing_fitness"]+.17*clock["resilience"]+.08*donor["baseline_resilience"]-.07*donor["stress_liability"],0,1))
        lineage=float(np.clip(.62+.14*clock["resilience"]+.09*donor["baseline_resilience"]-.05*donor["stress_liability"],0,1))
        resilience=float(np.clip(.48+.36*clock["resilience"]+.12*donor["baseline_resilience"]-.08*donor["stress_liability"],0,1))
        return {"expansion":expansion,"lineage_fidelity":lineage,"differentiated_function":cg["differentiated_function"],"antigen_routing_score":cf["antigen_routing_score"],"resilience":resilience,"manufacturing_fitness":cg["manufacturing_fitness"],"inflammatory_liability":cf["inflammatory_liability"],"off_target_liability":cf["off_target_liability"]}
    @staticmethod
    def score_state(x):
        return float(np.clip(.16*x[0]+.15*x[1]+.22*x[2]+.18*x[3]+.16*x[4]+.13*x[5]-.20*max(x[6]-.30,0)-.25*max(x[7]-.22,0),0,1))
    def evaluate(self,d:GenerativeTherapeuticDesign,parent,donor,clock)->dict:
        base=self.base_state(parent,donor,clock); x=np.array([base[k] for k in OUTCOMES[:-1]],float); q=self.filter.evaluate(d)
        axes=[]; late_diff=False; early_state=False
        for c in d.components:
            axes.append(c.target_axis); eff=BASE_EFFECTS[c.target_axis].copy(); beneficial=TARGET_AXES[c.target_axis]["beneficial_direction"]==c.direction
            sign=1.0 if beneficial else -.78
            strength=float(np.clip(c.strength,.35,1.15)); timing=1.0
            if c.schedule_type=="pulsed": timing*=1.06
            if c.schedule_type=="sinusoidal": timing*=1.04
            if c.period_h==12 and c.target_axis in {"MPO_REDOX","IRE1A_XBP1","NRF2","AMPK","MITO_QC"}: timing*=1.06
            if c.start_h>=24 and c.target_axis=="MYELOID_DIFFERENTIATION": timing*=1.28; late_diff=True
            if c.start_h<18 and c.target_axis in {"MPO_REDOX","IRE1A_XBP1","NRF2","AMPK","MITO_QC","LIPID_HOMEOSTASIS"}: early_state=True
            modality_scale={"small_molecule":.95,"protein":1.08,"regulatory_element":1.00}[c.modality]
            x += sign*strength*timing*modality_scale*eff
            # Over-driving a continuous intervention adds burden independent of molecular-property quality.
            if c.schedule_type=="continuous" and strength>.90:
                x[6]+= .008*(strength-.90)/.25; x[5]-=.006*(strength-.90)/.25
            if c.modality=="regulatory_element" and c.start_h<12 and c.target_axis=="MYELOID_DIFFERENTIATION": x[0]-=.020*strength
        aset=set(axes)
        if {"MPO_REDOX","IRE1A_XBP1"}.issubset(aset): x[[0,4,5]] += np.array([.014,.016,.008])
        if {"NRF2","MITO_QC"}.issubset(aset): x[[2,4]] += np.array([.016,.018])
        if early_state and late_diff: x[[1,2,3]] += np.array([.010,.020,.010])
        if "SAFETY_GATE" in aset and len(aset)>1: x[[6,7]] -= np.array([.010,.012])
        # Manufacturability affects realized state, but molecular docking/interface scores are not the efficacy objective.
        x[5] += .035*(q.aggregate_manufacturability-.70) - .018*max(0,len(d.components)-2)
        x[2] += .010*(q.aggregate_manufacturability-.70)
        x[6] += .030*q.max_component_liability*max(0,len(d.components)-1)
        x[7] += .020*q.max_component_liability*max(0,len(d.components)-1)
        # Donor-specific state sensitivity.
        x[0]+= .016*(donor["baseline_resilience"]-.62); x[2]+= .018*(donor["baseline_mito"]-.62); x[4]-=.018*(donor["stress_liability"]-.32)
        x[6]+= .025*(donor["inflammation_susceptibility"]-.28); x[7]+= .022*(donor["off_target_susceptibility"]-.25)
        key=f"{self.seed}|{d.therapy_id}|{donor['donor_id']}"; u=int(hashlib.sha256(key.encode()).hexdigest()[:12],16)/float(16**12); noise=(u-.5)*.012
        x[:6]+=np.array([1,.35,-.30,.25,.45,.20])*noise; x[6:8]+=np.array([.30,.25])*abs(noise)
        x=np.clip(x,0,1)
        # Whole-cell score prioritizes state/functional benefit and penalizes safety; molecular properties never enter directly.
        therapeutic=self.score_state(x)
        out={k:float(v) for k,v in zip(OUTCOMES[:-1],x)}; out["therapeutic_state_score"]=therapeutic; out.update({f"quality_{k}":v for k,v in q.to_dict().items() if isinstance(v,(int,float,bool))}); return out
