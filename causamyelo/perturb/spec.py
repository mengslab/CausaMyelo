from __future__ import annotations
from dataclasses import dataclass, asdict
import math

@dataclass(frozen=True)
class PerturbationComponent:
    component_id: str
    modality: str  # crispri | crispra | pharmacology
    target: str
    direction: float
    dose: float
    start_h: float=0.0
    duration_h: float=72.0
    schedule_type: str="continuous"  # continuous | pulsed | sinusoidal
    period_h: float=12.0
    pulse_width_h: float=3.0
    phase_h: float=0.0

    def activity_at(self,time_h:float)->float:
        if time_h < self.start_h or time_h > self.start_h+self.duration_h:
            return 0.0
        if self.schedule_type=="continuous": gate=1.0
        elif self.schedule_type=="pulsed":
            x=(time_h-self.start_h-self.phase_h)%self.period_h
            gate=float(x<self.pulse_width_h)
        elif self.schedule_type=="sinusoidal":
            x=2*math.pi*(time_h-self.start_h-self.phase_h)/self.period_h
            gate=0.5+0.5*math.cos(x)
        else: raise ValueError(f"Unsupported schedule_type: {self.schedule_type}")
        modality_gain={"crispri":1.0,"crispra":1.0,"pharmacology":0.82}.get(self.modality,0.75)
        return float(self.direction*self.dose*modality_gain*gate)

    def to_dict(self): return asdict(self)

@dataclass(frozen=True)
class PerturbationProgram:
    intervention_id: str
    components: tuple[PerturbationComponent,...]
    held_out: bool=False
    description: str=""

    def direct_stimulus(self,time_h:float)->dict[str,float]:
        out={}
        for c in self.components: out[c.target]=out.get(c.target,0.0)+c.activity_at(time_h)
        return out

    def cumulative_exposure(self,time_h:float,step_h:float=1.0)->dict[str,float]:
        # deterministic coarse integration for adapter features; not used as biological PK/PD.
        if time_h<=0: return {}
        n=max(1,int(round(time_h/step_h)))
        vals={}
        for i in range(n):
            t=(i+0.5)*time_h/n
            for k,v in self.direct_stimulus(t).items(): vals[k]=vals.get(k,0.0)+v*time_h/n
        return vals
