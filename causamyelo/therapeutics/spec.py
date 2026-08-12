from __future__ import annotations
from dataclasses import dataclass, asdict, replace
from typing import Literal

MODALITIES = ("small_molecule", "protein", "regulatory_element")
TARGET_AXES = {
    "MPO_REDOX": {"beneficial_direction": "inhibit"},
    "IRE1A_XBP1": {"beneficial_direction": "activate"},
    "PERK_ATF4_CHOP": {"beneficial_direction": "inhibit"},
    "NRF2": {"beneficial_direction": "activate"},
    "AMPK": {"beneficial_direction": "activate"},
    "MTOR": {"beneficial_direction": "inhibit"},
    "MITO_QC": {"beneficial_direction": "activate"},
    "LIPID_HOMEOSTASIS": {"beneficial_direction": "activate"},
    "MYELOID_DIFFERENTIATION": {"beneficial_direction": "activate"},
    "SAFETY_GATE": {"beneficial_direction": "activate"},
}

SMALL_MOLECULE_SCAFFOLDS = {
    "SM-A": {"property": .86, "synth": .74, "selectivity": .63, "liability": .18},
    "SM-B": {"property": .78, "synth": .88, "selectivity": .72, "liability": .12},
    "SM-C": {"property": .91, "synth": .59, "selectivity": .55, "liability": .27},
    "SM-D": {"property": .72, "synth": .92, "selectivity": .82, "liability": .08},
    "SM-E": {"property": .83, "synth": .69, "selectivity": .76, "liability": .14},
}

PROTEIN_FORMATS = {
    "PROT-mini": {"interface": .75, "stability": .82, "manufacturability": .86, "burden": .10},
    "PROT-domain": {"interface": .88, "stability": .72, "manufacturability": .67, "burden": .18},
    "PEP-cyclic": {"interface": .81, "stability": .68, "manufacturability": .79, "burden": .12},
    "PROT-multidomain": {"interface": .94, "stability": .58, "manufacturability": .54, "burden": .28},
}

REGULATORY_ARCHITECTURES = {
    "REG-GMP-state": {"specificity": .87, "manufacturability": .82, "expression_burden": .10, "temporal_control": .70},
    "REG-stress-responsive": {"specificity": .82, "manufacturability": .77, "expression_burden": .12, "temporal_control": .91},
    "REG-myeloid-late": {"specificity": .91, "manufacturability": .74, "expression_burden": .14, "temporal_control": .86},
    "REG-clock-gated": {"specificity": .85, "manufacturability": .66, "expression_burden": .16, "temporal_control": .95},
    "REG-constitutive": {"specificity": .58, "manufacturability": .90, "expression_burden": .30, "temporal_control": .20},
}

SCHEDULE_TYPES = ("continuous", "pulsed", "sinusoidal")

@dataclass(frozen=True)
class TherapeuticComponent:
    component_id: str
    modality: Literal["small_molecule", "protein", "regulatory_element"]
    variant_id: str
    target_axis: str
    direction: Literal["activate", "inhibit"]
    strength: float
    start_h: float
    duration_h: float
    schedule_type: Literal["continuous", "pulsed", "sinusoidal"]
    period_h: float | None = None
    pulse_width_h: float | None = None
    phase_h: float | None = None
    def to_dict(self): return asdict(self)

@dataclass(frozen=True)
class GenerativeTherapeuticDesign:
    therapy_id: str
    parent_car_fc_id: str
    metabolic_program_id: str
    components: tuple[TherapeuticComponent, ...]
    origin: str = "generated"
    generation: int = 0
    parent_id: str | None = None
    def to_dict(self):
        d=asdict(self); d["components"]=[c.to_dict() for c in self.components]; return d
    def with_components(self, components, **kwargs):
        return replace(self, components=tuple(components), **kwargs)

@dataclass(frozen=True)
class TherapeuticQualityProfile:
    molecular_property_score: float
    synthesizability_score: float
    protein_interface_score: float
    protein_manufacturability_score: float
    regulatory_specificity_score: float
    regulatory_manufacturability_score: float
    schedule_feasibility_score: float
    combination_complexity_score: float
    aggregate_manufacturability: float
    aggregate_property_score: float
    max_component_liability: float
    filter_passed: bool
    filter_reasons: tuple[str, ...] = ()
    biological_molecular_prediction: bool = False
    def to_dict(self): return asdict(self)
