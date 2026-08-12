from __future__ import annotations
import hashlib, math
import numpy as np
from causamyelo.car_gmp.spec import BINDERS, HINGES, TMS, SIGNALS, PROMOTERS
from causamyelo.car_gmp.structure import LocalStructureProxy
from .spec import CARFcArchitecture, FC_ARCHITECTURES, LINKERS, GLYCO_STATES, PERSISTENCE_PROGRAMS
from .models import LocalFcRInteractionModel, HostAPCModel

BENEFITS=["direct_phagocytosis","host_phagocyte_recruitment","antigen_acquisition","cross_presentation","endogenous_tcell_activation","antigen_routing_score"]
LIABILITIES=["inflammatory_liability","off_target_liability"]

class SyntheticCARFcOracle:
    """Independent deterministic synthetic CAR-Fc outcome oracle for software validation only."""
    def __init__(self,seed=127): self.seed=seed; self.struct=LocalStructureProxy(); self.fcr=LocalFcRInteractionModel(); self.apc=HostAPCModel()
    def evaluate(self,d:CARFcArchitecture,donor:dict,clock:dict)->dict:
        car=d.car; b=BINDERS[car.binder]; h=HINGES[car.hinge]; tm=TMS[car.transmembrane]; sig=SIGNALS[car.signaling]; prom=PROMOTERS[car.promoter]
        fc=FC_ARCHITECTURES[d.fc_architecture]; l=LINKERS[d.fc_linker]; gly=GLYCO_STATES[d.glyco_state]; pers=PERSISTENCE_PROGRAMS[d.persistence_program]; st=self.struct.predict(car); fcr=self.fcr.predict(d,donor)
        res=float(clock["resilience"]); ad=float(clock["adaptive_upr"]); term=float(clock["terminal_upr"]); mito=float(clock["mitochondrial_reserve"]); lipid=float(clock["lipid_stress"]); coh=float(clock["clock_coherence"])
        stress=float(donor["stress_liability"]); host_inn=float(donor["host_innate_receptivity"]); offsus=float(donor["off_target_susceptibility"]); inflam_sus=float(donor["inflammation_susceptibility"])
        expr=prom["base_expression"]*car.expression_scale*(.91+.13*res-.06*stress)
        density=float(np.clip(d.receptor_density*(.88+.14*expr),.2,1.1))
        geometry=float(np.clip(l["transfer_geometry"]-.12*l["steric"]+.08*h["flexibility"],0,1))
        structure=.48*st.interface_confidence+.32*st.fold_confidence-.12*st.steric_risk-.08*st.aggregation_risk
        direct=float(np.clip(.10+.20*b["affinity"]+.14*b["specificity"]+.20*sig["phagocytic"]+.10*structure+.08*res+.06*mito+.05*ad+.08*density-.07*term-.05*lipid-.04*stress,0,1))
        host=float(np.clip(.12+.34*fcr.host_phagocyte_engagement+.18*fc["apc_capture"]+.14*geometry+.10*host_inn+.08*res+.04*density-.05*term,0,1))
        apc=self.apc.predict(direct,fcr,geometry,clock,donor)
        persistence=float(np.clip(.15+.38*pers["window"]+.18*pers["clearance_control"]+.10*res+.08*coh-.08*stress-.08*pers["persistence_risk"],0,1))
        inflammation=float(np.clip(.05+.38*fc["inflammation_base"]+.18*gly["inflammation_shift"]+.16*sig["activation"]*density+.12*fcr.activating_score+.10*inflam_sus+.08*term-.07*res-.05*pers["clearance_control"],0,1))
        offtarget=float(np.clip(.03+.34*fc["offtarget_base"]+.18*gly["offtarget_shift"]+.14*(1-b["specificity"])+.12*density+.12*offsus+.08*pers["persistence_risk"]-.06*pers["clearance_control"],0,1))
        routing=float(np.clip(.16*direct+.19*host+.18*apc["antigen_acquisition"]+.20*apc["cross_presentation"]+.19*apc["endogenous_tcell_activation"]+.08*pers["host_handoff"]-.12*inflammation-.10*offtarget,0,1))
        key=f"{self.seed}|{car.binder}|{car.hinge}|{car.transmembrane}|{car.signaling}|{car.promoter}|{car.expression_scale:.4f}|{d.fc_architecture}|{d.fc_linker}|{d.glyco_state}|{d.receptor_density:.4f}|{d.persistence_program}|{donor['donor_id']}"
        u=int(hashlib.sha256(key.encode()).hexdigest()[:12],16)/float(16**12); noise=(u-.5)*.012
        direct=float(np.clip(direct+noise,0,1)); routing=float(np.clip(routing+.35*noise,0,1)); inflammation=float(np.clip(inflammation-.15*noise,0,1))
        return {"direct_phagocytosis":direct,"host_phagocyte_recruitment":host,**apc,"persistence_score":persistence,"inflammatory_liability":inflammation,"off_target_liability":offtarget,"antigen_routing_score":routing,"effective_receptor_density":density,**fcr.to_dict()}
