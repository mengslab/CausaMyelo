from __future__ import annotations
from typing import Literal
from pydantic import Field
from .base import CMBaseModel

SourceType = Literal["cord_blood", "bone_marrow", "mobilized_peripheral_blood", "other"]
ModalityType = Literal["rna", "atac", "protein", "metabolomics", "lipidomics", "functional", "imaging", "lineage_barcode", "spatial", "other"]

class Donor(CMBaseModel):
    donor_id: str
    source_type: SourceType
    cohort: str | None = None
    attributes: dict[str, str | int | float | bool | None] = Field(default_factory=dict)

class Experiment(CMBaseModel):
    experiment_id: str
    protocol_name: str
    condition: str
    batch_id: str | None = None
    time_unit: Literal["hour", "day"] = "day"

class Sample(CMBaseModel):
    sample_id: str
    donor_id: str
    experiment_id: str
    timepoint: float
    condition: str
    replicate: int = 1

class ModalityAsset(CMBaseModel):
    asset_id: str
    sample_id: str | None = None
    modality: ModalityType
    path: str
    feature_id_column: str | None = None
    observation_id_column: str = "cell_id"
    metadata: dict[str, str | int | float | bool | None] = Field(default_factory=dict)
