from __future__ import annotations
from dataclasses import dataclass, asdict

BINDERS = {
    "BND-A": {"family":"synthetic_reference_A","affinity":0.66,"specificity":0.90,"stability":0.86,"developability":0.84},
    "BND-B": {"family":"synthetic_reference_B","affinity":0.80,"specificity":0.84,"stability":0.78,"developability":0.75},
    "BND-C": {"family":"synthetic_reference_C","affinity":0.59,"specificity":0.95,"stability":0.91,"developability":0.90},
    "BND-D": {"family":"synthetic_reference_D","affinity":0.73,"specificity":0.92,"stability":0.88,"developability":0.86},
}
HINGES = {
    "H-short": {"length":0.30,"flexibility":0.36,"steric_base":0.18},
    "H-medium": {"length":0.56,"flexibility":0.62,"steric_base":0.10},
    "H-long": {"length":0.82,"flexibility":0.78,"steric_base":0.20},
}
TMS = {
    "TM-CD8like": {"stability":0.86,"tonic":0.18,"manufacturing":0.87},
    "TM-CD28like": {"stability":0.78,"tonic":0.30,"manufacturing":0.80},
    "TM-FcRlike": {"stability":0.83,"tonic":0.24,"manufacturing":0.84},
}
SIGNALS = {
    "SIG-FcRgamma": {"phagocytic":0.80,"activation":0.72,"tonic":0.24,"metabolic_cost":0.24},
    "SIG-DAP12": {"phagocytic":0.85,"activation":0.79,"tonic":0.32,"metabolic_cost":0.31},
    "SIG-CD3z": {"phagocytic":0.70,"activation":0.86,"tonic":0.43,"metabolic_cost":0.38},
    "SIG-FcRgamma-PI3K": {"phagocytic":0.89,"activation":0.82,"tonic":0.35,"metabolic_cost":0.34},
}
PROMOTERS = {
    "EXP-low": {"base_expression":0.48,"variance":0.06,"burden":0.12},
    "EXP-balanced": {"base_expression":0.72,"variance":0.05,"burden":0.22},
    "EXP-high": {"base_expression":0.94,"variance":0.08,"burden":0.38},
    "EXP-myeloid": {"base_expression":0.76,"variance":0.04,"burden":0.18},
}

@dataclass(frozen=True)
class CARArchitecture:
    car_id: str
    binder: str
    hinge: str
    transmembrane: str
    signaling: str
    promoter: str
    expression_scale: float
    metabolic_program_id: str
    origin: str = "generated"
    generation: int = 0
    parent_id: str | None = None

    def to_dict(self):
        return asdict(self)

    def modular_features(self):
        b=BINDERS[self.binder]; h=HINGES[self.hinge]; tm=TMS[self.transmembrane]; s=SIGNALS[self.signaling]; p=PROMOTERS[self.promoter]
        return {
            **{f"binder__{k}":v for k,v in b.items() if isinstance(v,(int,float))},
            **{f"hinge__{k}":v for k,v in h.items()},
            **{f"tm__{k}":v for k,v in tm.items()},
            **{f"signal__{k}":v for k,v in s.items()},
            **{f"promoter__{k}":v for k,v in p.items()},
            "expression_scale":float(self.expression_scale),
        }

PREDEFINED_BASELINES = [
    CARArchitecture("BASE-FCRG","BND-A","H-medium","TM-CD8like","SIG-FcRgamma","EXP-balanced",0.78,"CLOCK-BASELINE","predefined"),
    CARArchitecture("BASE-DAP12","BND-B","H-medium","TM-CD28like","SIG-DAP12","EXP-balanced",0.82,"CLOCK-BASELINE","predefined"),
    CARArchitecture("BASE-CD3Z","BND-A","H-long","TM-CD28like","SIG-CD3z","EXP-high",0.88,"CLOCK-BASELINE","predefined"),
]
