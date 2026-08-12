from __future__ import annotations
from dataclasses import dataclass, asdict
from causamyelo.car_gmp.spec import CARArchitecture

FC_ARCHITECTURES = {
    "FC-IgG1-like": {"activating_bias":0.82,"inhibitory_bias":0.30,"apc_capture":0.80,"inflammation_base":0.34,"offtarget_base":0.25},
    "FC-IgG2-like": {"activating_bias":0.58,"inhibitory_bias":0.36,"apc_capture":0.66,"inflammation_base":0.20,"offtarget_base":0.18},
    "FC-IgG4-like": {"activating_bias":0.44,"inhibitory_bias":0.46,"apc_capture":0.55,"inflammation_base":0.13,"offtarget_base":0.12},
    "FC-ActBias-A": {"activating_bias":0.88,"inhibitory_bias":0.22,"apc_capture":0.86,"inflammation_base":0.30,"offtarget_base":0.20},
    "FC-Balanced-B": {"activating_bias":0.73,"inhibitory_bias":0.27,"apc_capture":0.83,"inflammation_base":0.21,"offtarget_base":0.15},
}
LINKERS = {
    "FCL-short": {"length":0.30,"flexibility":0.32,"transfer_geometry":0.58,"steric":0.19},
    "FCL-medium": {"length":0.55,"flexibility":0.60,"transfer_geometry":0.89,"steric":0.08},
    "FCL-long": {"length":0.82,"flexibility":0.78,"transfer_geometry":0.74,"steric":0.17},
}
GLYCO_STATES = {
    "GLY-neutral": {"activating_shift":0.00,"apc_shift":0.00,"inflammation_shift":0.00,"offtarget_shift":0.00},
    "GLY-activating-like": {"activating_shift":0.10,"apc_shift":0.05,"inflammation_shift":0.07,"offtarget_shift":0.04},
    "GLY-balanced": {"activating_shift":0.05,"apc_shift":0.07,"inflammation_shift":0.01,"offtarget_shift":0.01},
    "GLY-regulated": {"activating_shift":0.02,"apc_shift":0.04,"inflammation_shift":-0.04,"offtarget_shift":-0.02},
}
PERSISTENCE_PROGRAMS = {
    "PERS-transient": {"window":0.45,"host_handoff":0.90,"persistence_risk":0.10,"clearance_control":0.92},
    "PERS-balanced": {"window":0.68,"host_handoff":0.84,"persistence_risk":0.18,"clearance_control":0.86},
    "PERS-extended": {"window":0.86,"host_handoff":0.69,"persistence_risk":0.38,"clearance_control":0.66},
    "PERS-switchable": {"window":0.76,"host_handoff":0.88,"persistence_risk":0.15,"clearance_control":0.94},
}

@dataclass(frozen=True)
class CARFcArchitecture:
    car_fc_id: str
    car: CARArchitecture
    fc_architecture: str
    fc_linker: str
    glyco_state: str
    receptor_density: float
    persistence_program: str
    origin: str = "generated"
    generation: int = 0
    parent_id: str | None = None
    def to_dict(self):
        d=asdict(self); d["car"]=self.car.to_dict(); return d

PREDEFINED_CAR_FC_BASELINES = [
    CARFcArchitecture("BASE-CARFC-1", CARArchitecture("BASE-FCRG","BND-A","H-medium","TM-CD8like","SIG-FcRgamma","EXP-balanced",0.78,"CLOCK-BASELINE","predefined"), "FC-IgG1-like","FCL-medium","GLY-neutral",0.72,"PERS-balanced","predefined"),
    CARFcArchitecture("BASE-CARFC-2", CARArchitecture("BASE-DAP12","BND-B","H-medium","TM-CD28like","SIG-DAP12","EXP-balanced",0.82,"CLOCK-BASELINE","predefined"), "FC-IgG2-like","FCL-medium","GLY-balanced",0.70,"PERS-transient","predefined"),
    CARFcArchitecture("BASE-CARFC-3", CARArchitecture("BASE-FCRG2","BND-C","H-medium","TM-FcRlike","SIG-FcRgamma-PI3K","EXP-myeloid",0.76,"CLOCK-BASELINE","predefined"), "FC-Balanced-B","FCL-short","GLY-regulated",0.66,"PERS-switchable","predefined"),
]
