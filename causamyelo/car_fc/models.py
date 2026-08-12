from __future__ import annotations
from dataclasses import dataclass, asdict
import numpy as np
from .spec import FC_ARCHITECTURES, GLYCO_STATES, PERSISTENCE_PROGRAMS, CARFcArchitecture

@dataclass(frozen=True)
class FcRInteractionPrediction:
    activating_score: float
    inhibitory_score: float
    activating_inhibitory_ratio: float
    host_phagocyte_engagement: float
    apc_capture_potential: float
    model: str = "local-fcr-interaction-proxy"
    biological_binding_prediction: bool = False
    def to_dict(self): return asdict(self)

class LocalFcRInteractionModel:
    """Deterministic synthetic Fc/FcR interaction proxy for software validation only."""
    name="local-fcr-interaction-proxy"
    def predict(self,design:CARFcArchitecture, donor:dict|None=None)->FcRInteractionPrediction:
        f=FC_ARCHITECTURES[design.fc_architecture]; g=GLYCO_STATES[design.glyco_state]
        donor=donor or {}; innate=float(donor.get("host_innate_receptivity",0.70)); suppress=float(donor.get("host_inhibitory_tone",0.28))
        act=float(np.clip(f["activating_bias"]+g["activating_shift"]+0.05*(innate-.7),0,1))
        inh=float(np.clip(f["inhibitory_bias"]+0.08*suppress,0,1))
        ratio=float(act/max(inh,0.05))
        host=float(np.clip(.55*act+.22*(1-inh)+.18*innate+.05*design.receptor_density,0,1))
        apc=float(np.clip(.58*f["apc_capture"]+.18*g["apc_shift"]+.14*host+.10*innate,0,1))
        return FcRInteractionPrediction(act,inh,ratio,host,apc)

class HostAPCModel:
    """Synthetic host-APC routing layer. No biological/clinical validation claim."""
    name="local-host-apc-proxy"
    def predict(self,direct_phagocytosis:float,fcr:FcRInteractionPrediction,geometry:float,clock:dict,donor:dict)->dict:
        resilience=float(clock["resilience"]); terminal=float(clock["terminal_upr"]); mito=float(clock["mitochondrial_reserve"])
        apc_health=float(donor.get("host_apc_health",.72)); tcell=float(donor.get("host_tcell_receptivity",.68))
        antigen_acquisition=float(np.clip(.26*direct_phagocytosis+.34*fcr.apc_capture_potential+.20*geometry+.10*resilience+.10*apc_health-.06*terminal,0,1))
        cross_presentation=float(np.clip(.18*direct_phagocytosis+.34*antigen_acquisition+.18*mito+.16*apc_health+.10*fcr.host_phagocyte_engagement-.05*terminal,0,1))
        tcell_activation=float(np.clip(.14*direct_phagocytosis+.37*cross_presentation+.20*tcell+.14*antigen_acquisition+.10*resilience-.05*terminal,0,1))
        return {"antigen_acquisition":antigen_acquisition,"cross_presentation":cross_presentation,"endogenous_tcell_activation":tcell_activation}
