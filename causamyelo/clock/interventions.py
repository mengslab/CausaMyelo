from __future__ import annotations
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class TemporalIntervention:
    intervention_id: str
    target_axis: str
    schedule_type: str
    amplitude: float
    period_h: float | None = None
    pulse_width_h: float | None = None
    phase_h: float = 0.0

    def value_at(self, time_h: float) -> float:
        if self.schedule_type == "continuous":
            return float(self.amplitude)
        if self.schedule_type == "pulsed":
            if not self.period_h or not self.pulse_width_h:
                raise ValueError("Pulsed interventions require period_h and pulse_width_h")
            x = (time_h - self.phase_h) % self.period_h
            return float(self.amplitude if x < self.pulse_width_h else 0.0)
        if self.schedule_type == "sinusoidal":
            if not self.period_h:
                raise ValueError("Sinusoidal interventions require period_h")
            return float(self.amplitude * (0.5 + 0.5 * math.cos(2 * math.pi * (time_h - self.phase_h) / self.period_h)))
        if self.schedule_type == "none":
            return 0.0
        raise ValueError(f"Unsupported schedule_type: {self.schedule_type}")
