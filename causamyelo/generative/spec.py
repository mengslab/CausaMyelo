from __future__ import annotations
from dataclasses import dataclass, asdict
import math
import numpy as np

# Bounded synthetic design vocabulary. Cytokine entries map to abstract state effects in the
# synthetic oracle; they are not dosing recommendations or biological claims.
COMPONENT_LIBRARY = {
    "MPOi":   {"domain":"redox",     "target":"MPO",       "direction":-1.0, "modality":"pharmacology"},
    "NRF2a":  {"domain":"redox",     "target":"NRF2",      "direction":+1.0, "modality":"pharmacology"},
    "XBP1a":  {"domain":"upr",       "target":"XBP1",      "direction":+1.0, "modality":"pharmacology"},
    "PERKi":  {"domain":"upr",       "target":"PERK",      "direction":-1.0, "modality":"pharmacology"},
    "ATF6a":  {"domain":"upr",       "target":"ATF6",      "direction":+1.0, "modality":"pharmacology"},
    "AMPKa":  {"domain":"metabolic", "target":"AMPK",      "direction":+1.0, "modality":"pharmacology"},
    "MTORi":  {"domain":"metabolic", "target":"MTOR",      "direction":-1.0, "modality":"pharmacology"},
    "SCF":    {"domain":"cytokine",  "target":"CYTOKINE_SCF","direction":+1.0, "modality":"cytokine"},
    "IL3":    {"domain":"cytokine",  "target":"CYTOKINE_IL3","direction":+1.0, "modality":"cytokine"},
    "GMCSF":  {"domain":"cytokine",  "target":"CYTOKINE_GMCSF","direction":+1.0, "modality":"cytokine"},
}

@dataclass(frozen=True)
class GenerativeComponent:
    component_id: str
    action: str
    dose: float
    start_h: float
    duration_h: float
    schedule_type: str="continuous"   # continuous | pulsed | sinusoidal
    period_h: float=12.0
    pulse_width_h: float=3.0
    phase_h: float=0.0

    @property
    def meta(self): return COMPONENT_LIBRARY[self.action]
    def activity_at(self,time_h:float)->float:
        if time_h < self.start_h or time_h > self.start_h+self.duration_h: return 0.0
        if self.schedule_type=="continuous": gate=1.0
        elif self.schedule_type=="pulsed":
            gate=float(((time_h-self.start_h-self.phase_h)%self.period_h)<self.pulse_width_h)
        elif self.schedule_type=="sinusoidal":
            x=2*math.pi*(time_h-self.start_h-self.phase_h)/self.period_h; gate=.5+.5*math.cos(x)
        else: raise ValueError(self.schedule_type)
        return float(self.meta["direction"]*self.dose*gate)
    def to_dict(self): return {**asdict(self),**self.meta}

@dataclass(frozen=True)
class GenerativeProgram:
    program_id: str
    components: tuple[GenerativeComponent,...]
    origin: str="generated"
    generation: int=0
    parent_id: str|None=None
    def to_dict(self):
        return {"program_id":self.program_id,"origin":self.origin,"generation":self.generation,"parent_id":self.parent_id,"components":[c.to_dict() for c in self.components]}

ACTIONS=tuple(COMPONENT_LIBRARY)
DOMAINS=("upr","redox","metabolic","cytokine")
SCHEDULES=("continuous","pulsed","sinusoidal")

def program_features(program:GenerativeProgram)->dict[str,float]:
    """Fixed-size auditable encoding used by the v0.5 program-level surrogate."""
    out={"n_components":float(len(program.components)),"total_dose":float(sum(c.dose for c in program.components))}
    for d in DOMAINS:
        comps=[c for c in program.components if c.meta["domain"]==d]
        out[f"domain__{d}"]=float(bool(comps)); out[f"domain_dose__{d}"]=float(sum(c.dose for c in comps))
        out[f"domain_start__{d}"]=float(min([c.start_h for c in comps],default=0.0))
    grid=np.arange(0.0,72.0001,3.0)
    for a in ACTIONS:
        comps=[c for c in program.components if c.action==a]
        out[f"action__{a}"]=float(bool(comps)); out[f"dose__{a}"]=float(sum(c.dose for c in comps))
        out[f"start__{a}"]=float(min([c.start_h for c in comps],default=0.0))
        out[f"duration__{a}"]=float(sum(c.duration_h for c in comps))
        out[f"pulsed__{a}"]=float(any(c.schedule_type=="pulsed" for c in comps))
        vals=np.array([sum(abs(c.activity_at(float(t))) for c in comps) for t in grid],dtype=float)
        out[f"exposure__{a}"]=float(np.trapezoid(vals,grid)/72.0) if len(vals) else 0.0
        out[f"early_exposure__{a}"]=float(np.mean(vals[grid<=24])) if len(vals) else 0.0
        out[f"late_exposure__{a}"]=float(np.mean(vals[grid>=24])) if len(vals) else 0.0
    # Temporal summaries: early protection vs late maturation is a central design axis.
    out["early_component_fraction"]=float(np.mean([c.start_h<=12 for c in program.components])) if program.components else 0.0
    out["late_cytokine_fraction"]=float(np.mean([c.meta["domain"]=="cytokine" and c.start_h>=24 for c in program.components])) if program.components else 0.0
    out["pulsed_fraction"]=float(np.mean([c.schedule_type=="pulsed" for c in program.components])) if program.components else 0.0
    # Selected interaction terms make temporal composition learnable without exposing oracle equations.
    out["interaction__MPOi_XBP1a"]=out["exposure__MPOi"]*out["exposure__XBP1a"]
    out["interaction__XBP1a_AMPKa"]=out["exposure__XBP1a"]*out["exposure__AMPKa"]
    out["interaction__MPOi_AMPKa"]=out["exposure__MPOi"]*out["exposure__AMPKa"]
    out["interaction__early_SCF_late_GMCSF"]=out["early_exposure__SCF"]*out["late_exposure__GMCSF"]
    out["interaction__early_SCF_late_IL3"]=out["early_exposure__SCF"]*out["late_exposure__IL3"]
    return out
