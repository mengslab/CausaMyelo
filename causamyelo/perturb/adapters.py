from __future__ import annotations
import numpy as np
from .graph import SignedCausalGraph
from .spec import PerturbationProgram

class GEARSStyleAdapter:
    """Knowledge-graph perturbation adapter inspired by GEARS concepts.

    This is not the GEARS model. It exposes a stable adapter contract that can later
    call an external GEARS backend while v0.4.0 uses CausaMyelo's signed causal graph.
    """
    adapter_id="gears_style_signed_graph_v040"
    def __init__(self,graph:SignedCausalGraph): self.graph=graph
    def encode(self,program:PerturbationProgram,time_h:float)->dict[str,float]:
        direct=program.direct_stimulus(time_h)
        prop=self.graph.propagate(direct,steps=4,decay=.55)
        return {f"graph__{k}":v for k,v in prop.items()}

class TxPertStyleAdapter:
    """Dose/history/composition adapter inspired by TxPert-style generalization.

    This is not the TxPert model. It encodes intervention modality, dose, timing,
    combination size, and cumulative exposure so an external backend can be swapped in later.
    """
    adapter_id="txpert_style_history_v040"
    MODALITIES=("crispri","crispra","pharmacology")
    def __init__(self,graph:SignedCausalGraph): self.graph=graph
    def encode(self,program:PerturbationProgram,time_h:float)->dict[str,float]:
        comps=program.components
        out={"tx__n_components":float(len(comps)),"tx__time_h":float(time_h)}
        for m in self.MODALITIES: out[f"tx__modality_{m}"]=float(any(c.modality==m for c in comps))
        out["tx__mean_abs_dose"]=float(np.mean([abs(c.dose) for c in comps])) if comps else 0.0
        out["tx__max_abs_dose"]=float(max([abs(c.dose) for c in comps],default=0.0))
        out["tx__earliest_start_h"]=float(min([c.start_h for c in comps],default=0.0))
        out["tx__latest_start_h"]=float(max([c.start_h for c in comps],default=0.0))
        out["tx__pulsed_fraction"]=float(np.mean([c.schedule_type=="pulsed" for c in comps])) if comps else 0.0
        direct=program.direct_stimulus(time_h)
        cumulative=program.cumulative_exposure(time_h)
        for node in self.graph.nodes:
            out[f"tx__direct_{node}"]=float(direct.get(node,0.0))
            out[f"tx__cum_{node}"]=float(cumulative.get(node,0.0))
        return out
