from __future__ import annotations
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict

class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid')

class RealDataAsset(StrictModel):
    asset_id: str
    domain: Literal['gmp_state','gmp_longitudinal','car_gmp','car_fc','spatial_tumor','prospective_cycle','external_replication','calibration','negative_result','other']
    title: str
    source_type: Literal['local_file','public_repository','external_lab','internal_lab']
    synthetic: bool = False
    local_path: str | None = None
    repository: str | None = None
    accession: str | None = None
    doi: str | None = None
    sha256: str | None = None
    lab_id: str | None = None
    cohort_id: str | None = None
    status: Literal['metadata_only','available','ingested','validated','unavailable'] = 'metadata_only'
    notes: str | None = None

class ModelValidationEvidence(StrictModel):
    evidence_id: str
    task: Literal['gmp_state','temporal_metabolic','unseen_perturbation','generative_metabolic','car_gmp','car_fc','spatial_tumor']
    synthetic: bool = False
    prospective: bool = False
    external: bool = False
    dataset_ids: list[str] = Field(default_factory=list)
    train_donors: list[str] = Field(default_factory=list)
    test_donors: list[str] = Field(default_factory=list)
    train_contexts: list[str] = Field(default_factory=list)
    test_contexts: list[str] = Field(default_factory=list)
    primary_metric: str
    primary_value: float
    baseline_value: float | None = None
    threshold: float | None = None
    passed: bool
    model_freeze_sha256: str | None = None
    report_ref: str | None = None
    notes: str | None = None

class CalibrationEvidence(StrictModel):
    evidence_id: str
    synthetic: bool = False
    nominal_coverage: float = 0.90
    observed_coverage: float
    lower_allowed: float = 0.85
    upper_allowed: float = 0.95
    distribution_shift_evaluated: bool = False
    passed: bool
    report_ref: str | None = None

class ClosedLoopCycleEvidence(StrictModel):
    cycle_id: str
    synthetic: bool = False
    status: Literal['planned','running','completed','failed']
    model_freeze_sha256: str | None = None
    experiment_freeze_sha256: str | None = None
    preregistration_ref: str | None = None
    lims_ref: str | None = None
    eln_ref: str | None = None
    results_ref: str | None = None
    posterior_update_ref: str | None = None
    negative_results_included: bool = False
    lab_id: str | None = None

class ExternalReplicationEvidence(StrictModel):
    replication_id: str
    synthetic: bool = False
    external_lab_id: str
    originating_lab_id: str
    cohort_id: str | None = None
    result: Literal['replicated','partially_replicated','not_replicated','failed']
    report_ref: str | None = None

class NegativeResultEvidence(StrictModel):
    result_id: str
    synthetic: bool = False
    experiment_id: str
    result_type: Literal['negative','no_effect','failed_assay','toxicity','off_target','manufacturing_failure','other']
    recorded: bool = True
    report_ref: str | None = None
    notes: str | None = None

class DeploymentEvidence(StrictModel):
    reproducible: bool = False
    clean_run_command: str = 'sh run.sh'
    tests_passed: int = 0
    tests_total: int = 0
    release_manifest_ref: str | None = None
    manifest_verified: bool = False
    environment_ref: str | None = None

class EvidenceBundle(StrictModel):
    platform: str = 'CausaMyelo'
    release: str = '1.0.0'
    generated_at: str | None = None
    real_data_assets: list[RealDataAsset] = Field(default_factory=list)
    model_validations: list[ModelValidationEvidence] = Field(default_factory=list)
    calibration: list[CalibrationEvidence] = Field(default_factory=list)
    closed_loop_cycles: list[ClosedLoopCycleEvidence] = Field(default_factory=list)
    external_replications: list[ExternalReplicationEvidence] = Field(default_factory=list)
    negative_results: list[NegativeResultEvidence] = Field(default_factory=list)
    deployment: DeploymentEvidence = Field(default_factory=DeploymentEvidence)
    evidence_ledger_ref: str = 'evidence/v1.0.0_ledger.jsonl'
    required_docs: list[str] = Field(default_factory=list)
