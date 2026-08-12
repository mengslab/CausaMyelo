from __future__ import annotations
import hashlib, math
import numpy as np
from .spec import CARArchitecture, BINDERS, HINGES, TMS, SIGNALS, PROMOTERS
from .structure import LocalStructureProxy

OUTCOMES=["manufacturing_fitness","differentiated_function","joint_therapeutic_fitness"]

class SyntheticCARGMPOracle:
    """Independent deterministic synthetic outcome oracle for software validation only."""
    def __init__(self,seed=83): self.seed=seed; self.structure=LocalStructureProxy()
    def evaluate(self,car:CARArchitecture,donor:dict,clock:dict)->dict:
        b=BINDERS[car.binder]; h=HINGES[car.hinge]; tm=TMS[car.transmembrane]; s=SIGNALS[car.signaling]; p=PROMOTERS[car.promoter]; st=self.structure.predict(car)
        resilience=float(clock["resilience"]); adaptive=float(clock["adaptive_upr"]); terminal=float(clock["terminal_upr"]); mito=float(clock["mitochondrial_reserve"]); lipid=float(clock["lipid_stress"]); coherence=float(clock["clock_coherence"])
        donor_res=float(donor["baseline_resilience"]); donor_mito=float(donor["baseline_mito"]); donor_stress=float(donor["stress_liability"])
        expr=p["base_expression"]*car.expression_scale*(.90+.16*resilience-.08*donor_stress)
        tonic=s["tonic"]*expr + .18*p["burden"]
        metabolic_cost=s["metabolic_cost"]*expr
        expr_opt=math.exp(-((expr-(.66+.09*resilience))/.24)**2)
        structure_quality=.42*st.fold_confidence+.38*st.interface_confidence-.12*st.steric_risk-.08*st.aggregation_risk
        manufacturing=(.18+.15*b["stability"]+.10*b["developability"]+.10*tm["manufacturing"]+.11*expr_opt+.17*resilience+.08*adaptive+.07*mito+.05*coherence-.09*terminal-.08*lipid-.12*tonic-.08*metabolic_cost-.05*donor_stress+.04*donor_res)
        function=(.10+.16*b["affinity"]+.13*b["specificity"]+.17*s["phagocytic"]+.10*s["activation"]+.07*expr_opt+.12*resilience+.08*mito+.08*adaptive+.07*structure_quality-.10*terminal-.07*lipid-.10*tonic-.05*donor_stress+.03*donor_mito)
        # interaction terms make receptor ranking genuinely metabolic-state conditioned
        if car.signaling=="SIG-DAP12": function += .055*mito-.035*terminal
        if car.signaling=="SIG-FcRgamma-PI3K": function += .06*adaptive+.04*resilience-.035*lipid
        if car.promoter=="EXP-myeloid": manufacturing += .035*resilience; function += .025*coherence
        if car.hinge=="H-medium" and car.binder in {"BND-C","BND-D"}: function += .025
        receptor_sig=f"{car.binder}|{car.hinge}|{car.transmembrane}|{car.signaling}|{car.promoter}|{car.expression_scale:.4f}"; key=f"{self.seed}|{receptor_sig}|{donor['donor_id']}"; u=int(hashlib.sha256(key.encode()).hexdigest()[:10],16)/float(16**10)
        noise=(u-.5)*.018
        manufacturing=float(np.clip(manufacturing+noise,0,1)); function=float(np.clip(function-.35*noise,0,1)); joint=float(min(manufacturing,function)+.18*(manufacturing+function)/2)
        return {"manufacturing_fitness":manufacturing,"differentiated_function":function,"joint_therapeutic_fitness":float(joint),"effective_expression":float(expr),"tonic_burden":float(tonic),**st.to_dict()}
