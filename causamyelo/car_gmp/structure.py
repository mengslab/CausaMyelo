from __future__ import annotations
from dataclasses import dataclass, asdict
import hashlib
import numpy as np
from .spec import CARArchitecture, BINDERS, HINGES, TMS

@dataclass(frozen=True)
class StructurePrediction:
    car_id: str
    fold_confidence: float
    interface_confidence: float
    steric_risk: float
    aggregation_risk: float
    predictor: str="local-deterministic-structure-proxy"
    biological_structure_prediction: bool=False
    def to_dict(self): return asdict(self)

class LocalStructureProxy:
    """Deterministic offline software proxy; not a 3D structure model or biological validation."""
    name="local-deterministic-structure-proxy"
    def predict(self,car:CARArchitecture)->StructurePrediction:
        b=BINDERS[car.binder]; h=HINGES[car.hinge]; tm=TMS[car.transmembrane]
        sig=f"{car.binder}|{car.hinge}|{car.transmembrane}|{car.signaling}|{car.promoter}|{car.expression_scale:.4f}"; seed=int(hashlib.sha256(sig.encode()).hexdigest()[:8],16); jitter=(seed%1000)/1000.0-.5
        fold=np.clip(.48+.28*b["stability"]+.18*tm["stability"]-.07*abs(car.expression_scale-.75)+.012*jitter,0,1)
        interface=np.clip(.32+.31*b["affinity"]+.25*b["specificity"]+.10*h["flexibility"]-.08*h["steric_base"]+.010*jitter,0,1)
        steric=np.clip(h["steric_base"]+.22*abs(h["length"]-.55)+.04*max(car.expression_scale-.9,0),0,1)
        aggregation=np.clip(.48-.35*b["developability"]+.12*max(car.expression_scale-.85,0)+.06*h["length"],0,1)
        return StructurePrediction(car.car_id,float(fold),float(interface),float(steric),float(aggregation))
