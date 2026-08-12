from __future__ import annotations
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid')

class Cycle1DataFreeze(StrictModel):
    cycle_id: str = 'CYCLE1'
    dataset_id: str
    source_path: str
    sha256: str
    synthetic: bool = False
    donors: list[str] = Field(default_factory=list)
    n_rows: int
    time_min_h: float
    time_max_h: float
    required_columns_present: bool
    longitudinal: bool
    frozen_at: str

class Cycle1ModelFreeze(StrictModel):
    cycle_id: str = 'CYCLE1'
    model_id: str
    artifact_path: str
    sha256: str
    dataset_sha256: str
    train_donors: list[str]
    calibration_donors: list[str]
    test_donors: list[str]
    feature_columns: list[str]
    targets: list[str]
    frozen_at: str

class PreregisteredPrediction(StrictModel):
    experiment_id: str
    arm_id: str
    prediction_status: Literal['model_based','hypothesis_only','not_available']
    predicted_expansion_delta: float | None = None
    predicted_lineage_delta: float | None = None
    predicted_function_delta: float | None = None
    uncertainty_level: Literal['low','moderate','high','not_calibrated'] = 'not_calibrated'
    rationale: str

class ExperimentArm(StrictModel):
    arm_id: str
    category: Literal['control','intervention','car_gmp','car_gmp_plus_conditioning']
    intervention_code: str
    car_code: str | None = None
    temporal_program: str
    primary_readouts: list[str]
    secondary_readouts: list[str]
    safety_readouts: list[str]
    status: Literal['frozen','executed','failed','cancelled'] = 'frozen'

class Cycle1ExperimentFreeze(StrictModel):
    cycle_id: str = 'CYCLE1'
    experiment_batch_id: str
    arms: list[ExperimentArm]
    predictions: list[PreregisteredPrediction]
    preregistration_path: str
    experiment_contract_path: str
    eln_manifest_path: str
    sha256: str
    frozen_at: str

class Cycle1ObservedResult(StrictModel):
    experiment_id: str
    arm_id: str
    donor_id: str
    outcome_status: Literal['success','negative','no_effect','failed_assay','toxicity','off_target','manufacturing_failure','other']
    expansion_fold: float | None = None
    lineage_fidelity: float | None = None
    differentiated_function: float | None = None
    viability: float | None = None
    notes: str | None = None

class Cycle1Status(StrictModel):
    cycle_id: str = 'CYCLE1'
    state: Literal[
        'AWAITING_REAL_GMP_DATA',
        'MODEL_FROZEN_AWAITING_WETLAB',
        'RESULTS_INGESTED_CALIBRATION_PENDING',
        'CYCLE1_COMPLETED'
    ]
    real_longitudinal_data_ingested: bool
    model_frozen: bool
    preregistration_frozen: bool
    wetlab_results_ingested: bool
    failure_reporting_complete: bool
    calibrated_uncertainty: bool
    strict_v1_validation_earned: bool = False
    notes: list[str] = Field(default_factory=list)
