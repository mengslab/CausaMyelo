from __future__ import annotations
import numpy as np
from .spec import GenerativeTherapeuticDesign, TherapeuticQualityProfile
from .adapters import LocalSmallMoleculeGenAIAdapter, LocalProteinGenAIAdapter, LocalRegulatoryGenAIAdapter

class TherapeuticManufacturabilityFilter:
    def __init__(self):
        self.sm=LocalSmallMoleculeGenAIAdapter(); self.prot=LocalProteinGenAIAdapter(); self.reg=LocalRegulatoryGenAIAdapter()
    def evaluate(self,d:GenerativeTherapeuticDesign)->TherapeuticQualityProfile:
        sm_prop=[]; sm_syn=[]; sm_liab=[]; prot_int=[]; prot_man=[]; reg_spec=[]; reg_man=[]; burdens=[]; temporal=[]
        for c in d.components:
            if c.modality=="small_molecule":
                p=self.sm.profile(c); sm_prop.append(p["docking_property_proxy"]); sm_syn.append(p["synthesizability"]); sm_liab.append(p["liability_proxy"])
            elif c.modality=="protein":
                p=self.prot.profile(c); prot_int.append(p["interface_proxy"]); prot_man.append(p["manufacturability"]); burdens.append(p["expression_burden"])
            else:
                p=self.reg.profile(c); reg_spec.append(p["specificity_proxy"]); reg_man.append(p["manufacturability"]); burdens.append(p["expression_burden"]); temporal.append(p["temporal_control"])
        molecular=float(np.mean(sm_prop)) if sm_prop else .70
        synth=float(min(sm_syn)) if sm_syn else 1.0
        pint=float(np.mean(prot_int)) if prot_int else .70
        pman=float(min(prot_man)) if prot_man else 1.0
        rspec=float(np.mean(reg_spec)) if reg_spec else .70
        rman=float(min(reg_man)) if reg_man else 1.0
        schedule_burden=np.mean([0.03 if c.schedule_type=="continuous" else 0.08 for c in d.components]) if d.components else 0
        stagger=np.std([c.start_h for c in d.components]) if len(d.components)>1 else 0.0
        schedule=float(np.clip(.96-schedule_burden-.0015*stagger,0,1))
        complexity=float(np.clip(1.0-.10*max(0,len(d.components)-1)-.03*sum(c.schedule_type!="continuous" for c in d.components),0,1))
        burden=float(max(burdens)) if burdens else 0.0
        max_liab=float(max(sm_liab+[burden,0.0]))
        agg_man=float(min(synth,pman,rman,schedule,complexity))
        agg_prop=float(np.mean([molecular,pint,rspec]))
        reasons=[]
        if synth < .55: reasons.append("small_molecule_synthesizability")
        if pman < .55: reasons.append("protein_manufacturability")
        if rman < .55: reasons.append("regulatory_manufacturability")
        if schedule < .62: reasons.append("schedule_feasibility")
        if complexity < .62: reasons.append("combination_complexity")
        if max_liab > .31: reasons.append("component_liability")
        return TherapeuticQualityProfile(molecular,synth,pint,pman,rspec,rman,schedule,complexity,agg_man,agg_prop,max_liab,not reasons,tuple(reasons),False)
