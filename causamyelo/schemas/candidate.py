from __future__ import annotations
from typing import Literal
from pydantic import Field
from .base import CMBaseModel

class GMPState(CMBaseModel):
    source_type: str | None = None
    state_label: str | None = None
    state_vector: dict[str, float] = Field(default_factory=dict)
    embedding_ref: str | None = None
    donor_id: str | None = None
    sample_id: str | None = None
    lineage_history_ref: str | None = None
    donor_latent_ref: str | None = None

class RhythmComponent(CMBaseModel):
    period_h: float
    amplitude: float | None = None
    phase_h: float | None = None
    harmonic_r2: float | None = None

class ClockAxisState(CMBaseModel):
    axis: str
    value: float | None = None
    reporter_ref: str | None = None
    rhythm_components: list[RhythmComponent] = Field(default_factory=list)

class TemporalInterventionSpec(CMBaseModel):
    intervention_id: str
    target_axis: str
    schedule_type: Literal["none", "continuous", "pulsed", "sinusoidal", "custom"]
    amplitude: float | None = None
    period_h: float | None = None
    pulse_width_h: float | None = None
    phase_h: float | None = None
    schedule_ref: str | None = None

class MetabolicClockProgram(CMBaseModel):
    status: Literal["not_defined", "proposed", "simulated", "tested", "validated"] = "not_defined"
    clock_axes: list[ClockAxisState] = Field(default_factory=list)
    interventions: list[TemporalInterventionSpec] = Field(default_factory=list)
    temporal_schedule: list[dict] = Field(default_factory=list)
    reporter_trajectory_ref: str | None = None
    rhythm_decomposition_ref: str | None = None
    prospective_prediction_ref: str | None = None
    resilience_window: dict[str, float | str | bool | None] = Field(default_factory=dict)

class CARDesign(CMBaseModel):
    status: Literal["not_defined", "generated", "simulated", "tested", "validated"] = "not_defined"
    antigen: str | None = None
    binder: dict | None = None
    hinge: dict | None = None
    transmembrane: dict | None = None
    signaling: list[dict] = Field(default_factory=list)
    expression_control: dict | None = None

class CARFcDesign(CMBaseModel):
    status: Literal["not_defined", "generated", "simulated", "tested", "validated"] = "not_defined"
    fc_subclass: str | None = None
    fc_receptor_profile: dict[str, float] = Field(default_factory=dict)
    linker_geometry: dict | None = None
    glyco_state: dict | None = None

class MolecularIntervention(CMBaseModel):
    intervention_id: str
    modality: Literal["small_molecule", "protein", "peptide", "genetic", "cytokine", "other"]
    target: str | None = None
    design_ref: str | None = None
    dose: float | None = None
    dose_unit: str | None = None
    timing: dict | None = None


class PerturbationComponentSpec(CMBaseModel):
    component_id: str
    modality: Literal["crispri", "crispra", "pharmacology"]
    target: str
    direction: Literal["inhibit", "activate"]
    dose: float | None = None
    dose_unit: str | None = None
    start_h: float = 0.0
    duration_h: float | None = None
    schedule_type: Literal["continuous", "pulsed", "sinusoidal", "custom"] = "continuous"
    period_h: float | None = None
    pulse_width_h: float | None = None
    phase_h: float | None = None

class CausalPerturbationProgram(CMBaseModel):
    intervention_id: str
    status: Literal["proposed", "simulated", "tested", "validated"] = "proposed"
    components: list[PerturbationComponentSpec] = Field(default_factory=list)
    causal_graph_ref: str | None = None
    gears_style_adapter: str | None = None
    txpert_style_adapter: str | None = None
    prediction_ref: str | None = None
    counterfactual_rollout_ref: str | None = None
    causal_attribution_ref: str | None = None
    unseen_intervention: bool = False
    baseline_comparators: dict[str, float | str] = Field(default_factory=dict)


class GeneratedClockComponent(CMBaseModel):
    component_id: str
    domain: Literal["upr", "redox", "metabolic", "cytokine"]
    action: str
    target: str
    modality: str
    dose: float
    start_h: float
    duration_h: float
    schedule_type: Literal["continuous", "pulsed", "sinusoidal"]
    period_h: float | None = None
    pulse_width_h: float | None = None
    phase_h: float | None = None

class GeneratedMetabolicClockProgram(CMBaseModel):
    program_id: str
    status: Literal["generated", "frozen", "simulated", "tested", "validated"] = "generated"
    components: list[GeneratedClockComponent] = Field(default_factory=list)
    generation: int | None = None
    parent_id: str | None = None
    predicted_objectives: dict[str, float] = Field(default_factory=dict)
    prospective_objectives: dict[str, float] = Field(default_factory=dict)
    simultaneous_improvement: bool | None = None
    model_freeze_sha256: str | None = None
    program_ref: str | None = None
    trajectory_ref: str | None = None
    evidence_ids: list[str] = Field(default_factory=list)



class CARStructurePrediction(CMBaseModel):
    predictor: str = "local-deterministic-structure-proxy"
    fold_confidence: float | None = None
    interface_confidence: float | None = None
    steric_risk: float | None = None
    aggregation_risk: float | None = None
    biological_structure_prediction: bool = False

class GeneratedCARGMPCandidate(CMBaseModel):
    car_gmp_id: str
    status: Literal["generated", "frozen", "simulated", "tested", "validated"] = "generated"
    binder_id: str
    hinge_id: str
    transmembrane_id: str
    signaling_id: str
    promoter_id: str
    expression_scale: float
    metabolic_program_id: str
    protein_binder_adapter: str | None = None
    structure_prediction: CARStructurePrediction | None = None
    predicted_manufacturing_fitness: float | None = None
    predicted_differentiated_function: float | None = None
    prospective_manufacturing_fitness: float | None = None
    prospective_differentiated_function: float | None = None
    manufacturing_gain_vs_baseline: float | None = None
    function_gain_vs_baseline: float | None = None
    metabolic_conditioning_ablation_ref: str | None = None
    model_freeze_sha256: str | None = None
    design_ref: str | None = None
    evidence_ids: list[str] = Field(default_factory=list)



class FcRInteractionProfile(CMBaseModel):
    model: str = "local-fcr-interaction-proxy"
    activating_score: float | None = None
    inhibitory_score: float | None = None
    activating_inhibitory_ratio: float | None = None
    host_phagocyte_engagement: float | None = None
    apc_capture_potential: float | None = None
    biological_binding_prediction: bool = False

class GeneratedCARFcCandidate(CMBaseModel):
    car_fc_id: str
    status: Literal["generated", "frozen", "simulated", "tested", "validated"] = "generated"
    parent_car_gmp_id: str | None = None
    fc_architecture: str
    fc_linker: str
    glyco_state: str
    receptor_density: float
    persistence_program: str
    metabolic_program_id: str
    fcr_interaction: FcRInteractionProfile | None = None
    predicted_antigen_routing_score: float | None = None
    predicted_host_phagocyte_recruitment: float | None = None
    predicted_cross_presentation: float | None = None
    predicted_endogenous_tcell_activation: float | None = None
    predicted_inflammatory_liability: float | None = None
    predicted_off_target_liability: float | None = None
    prospective_antigen_routing_score: float | None = None
    prospective_inflammatory_liability: float | None = None
    prospective_off_target_liability: float | None = None
    routing_gain_vs_baseline: float | None = None
    safe_donor_fraction: float | None = None
    model_freeze_sha256: str | None = None
    design_ref: str | None = None
    antigen_routing_ref: str | None = None
    persistence_ref: str | None = None
    evidence_ids: list[str] = Field(default_factory=list)



class GeneratedTherapeuticComponent(CMBaseModel):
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

class GenerativeTherapeuticQuality(CMBaseModel):
    aggregate_property_score: float | None = None
    aggregate_manufacturability: float | None = None
    synthesizability_score: float | None = None
    protein_manufacturability_score: float | None = None
    regulatory_manufacturability_score: float | None = None
    schedule_feasibility_score: float | None = None
    filter_passed: bool | None = None
    biological_molecular_prediction: bool = False

class GeneratedTherapeuticCandidate(CMBaseModel):
    therapy_id: str
    status: Literal["generated", "frozen", "simulated", "tested", "validated"] = "generated"
    parent_car_fc_id: str
    metabolic_program_id: str
    components: list[GeneratedTherapeuticComponent] = Field(default_factory=list)
    quality: GenerativeTherapeuticQuality | None = None
    selection_objective: Literal["whole_cell_state", "property_only"] = "whole_cell_state"
    predicted_cell_state: dict[str, float] = Field(default_factory=dict)
    prospective_cell_state: dict[str, float] = Field(default_factory=dict)
    prospective_state_gains: dict[str, float] = Field(default_factory=dict)
    safe_donor_fraction: float | None = None
    model_freeze_sha256: str | None = None
    design_ref: str | None = None
    prospective_validation_ref: str | None = None
    schedule_ref: str | None = None
    evidence_ids: list[str] = Field(default_factory=list)


class SpatialTumorPrediction(CMBaseModel):
    context_id: str | None = None
    spatial_model_id: str | None = None
    spatial_model_version: str | None = None
    cell_graph_ref: str | None = None
    gradient_ref: str | None = None
    spatial_features_ref: str | None = None
    migration_ref: str | None = None
    host_apc_interaction_ref: str | None = None
    prospective_prediction_ref: str | None = None
    spatial_vs_intrinsic_ref: str | None = None
    predicted_outcomes: dict[str, float] = Field(default_factory=dict)
    model_freeze_sha256: str | None = None
    synthetic_spatial_model: bool = True

class ClosedLoopExperimentRecord(CMBaseModel):
    experiment_id: str
    context_id: str | None = None
    therapy_id: str | None = None
    status: Literal["planned", "running", "completed", "failed"] = "planned"
    acquisition_score: float | None = None
    uncertainty: float | None = None
    model_freeze_sha256: str | None = None
    experiment_freeze_sha256: str | None = None
    lims_contract_ref: str | None = None
    eln_manifest_ref: str | None = None
    result_ref: str | None = None
    posterior_update_ref: str | None = None
    evidence_ids: list[str] = Field(default_factory=list)

class VirtualCellPrediction(CMBaseModel):
    model_id: str | None = None
    model_version: str | None = None
    dynamics_type: str | None = None
    latent_state_ref: str | None = None
    donor_latent_ref: str | None = None
    lineage_history_ref: str | None = None
    predicted_state_trajectory: list[dict] = Field(default_factory=list)
    predicted_outcomes: dict[str, float] = Field(default_factory=dict)
    counterfactual_rollouts_ref: str | None = None
    resilience_window_prediction_ref: str | None = None
    uncertainty_calibration_ref: str | None = None
    uncertainty: dict[str, float] = Field(default_factory=dict)
    distribution_shift_flags: list[str] = Field(default_factory=list)

class ProspectiveExperiment(CMBaseModel):
    experiment_id: str | None = None
    preregistration_ref: str | None = None
    model_freeze_ref: str | None = None
    status: Literal["not_planned", "planned", "running", "completed", "failed"] = "not_planned"
    outcomes_ref: str | None = None

class SafetyProgram(CMBaseModel):
    persistence_strategy: dict | None = None
    elimination_switch: dict | None = None
    genomic_stability_constraints: list[str] = Field(default_factory=list)
    off_target_constraints: list[str] = Field(default_factory=list)



class RealWorldDataLink(CMBaseModel):
    asset_id: str
    domain: str
    source_type: str
    synthetic: bool = False
    local_path: str | None = None
    accession: str | None = None
    doi: str | None = None
    sha256: str | None = None
    status: Literal["metadata_only", "available", "ingested", "validated", "unavailable"] = "metadata_only"

class ValidationCriterionStatus(CMBaseModel):
    criterion: str
    passed: bool
    evidence_ids: list[str] = Field(default_factory=list)
    notes: str | None = None

class PlatformValidationStatus(CMBaseModel):
    release: str = "1.0.0"
    strict_gate: bool = True
    status: Literal["NOT_VALIDATED", "VALIDATED"] = "NOT_VALIDATED"
    label_allowed: str = "research platform / validation candidate only"
    gate_report_ref: str | None = None
    criteria: list[ValidationCriterionStatus] = Field(default_factory=list)

class GMPReferenceStateLink(CMBaseModel):
    accession: str = "GSE150344"
    organism: str = "Mus musculus"
    reference_role: Literal["metadata_only", "real_state_reference", "frozen_transfer_model"] = "metadata_only"
    source_h5_ref: str | None = None
    source_h5_sha256: str | None = None
    model_ref: str | None = None
    model_sha256: str | None = None
    sample_map_ref: str | None = None
    fresh_reference_labels: list[str] = Field(default_factory=lambda: ["HSC","GMP","MEP","CMP","CLP"])
    heldout_transfer_label: str = "SCF/2i expanded bone marrow cell"
    transfer_summary_ref: str | None = None
    state_transfer_only: bool = True
    longitudinal: bool = False
    donor_holdout_available: bool = False
    evidence_ids: list[str] = Field(default_factory=list)


class GenAIArtifactLink(CMBaseModel):
    artifact_id: str
    role: str
    path: str
    sha256: str | None = None
    media_type: str | None = None

class GenAIExecutionRecord(CMBaseModel):
    run_id: str
    model_id: str
    task: str
    status: Literal["queued", "running", "completed", "failed", "blocked_environment"] = "queued"
    execution_profile: str | None = None
    input_ref: str | None = None
    artifacts: list[GenAIArtifactLink] = Field(default_factory=list)
    metrics: dict = Field(default_factory=dict)
    evidence_ids: list[str] = Field(default_factory=list)
    truthfulness: str | None = None



class IntegratedDesignSnapshot(CMBaseModel):
    session_id: str | None = None
    stage: str | None = None
    dataset_id: str | None = None
    selected_candidate_id: str | None = None
    pareto_rank: int | None = None
    whole_cell_reward: float | None = None
    structure_score: float | None = None
    structure_source: str | None = None
    provenance_ref: str | None = None
    experiment_freeze_ref: str | None = None
    report_ref: str | None = None
    figure_bundle_ref: str | None = None
    evidence_ids: list[str] = Field(default_factory=list)

class TherapeuticCandidate(CMBaseModel):
    """Stable top-level object intended to survive all future CausaMyelo releases."""
    candidate_id: str
    name: str | None = None
    indication: str | None = None
    development_status: Literal["concept", "generated", "simulated", "in_vitro", "in_vivo", "prospective", "replicated"] = "concept"
    gmp_state: GMPState = Field(default_factory=GMPState)
    gmp_reference: GMPReferenceStateLink = Field(default_factory=GMPReferenceStateLink)
    metabolic_clock: MetabolicClockProgram = Field(default_factory=MetabolicClockProgram)
    car: CARDesign = Field(default_factory=CARDesign)
    car_fc: CARFcDesign = Field(default_factory=CARFcDesign)
    molecular_interventions: list[MolecularIntervention] = Field(default_factory=list)
    virtual_cell: VirtualCellPrediction = Field(default_factory=VirtualCellPrediction)
    perturbation_programs: list[CausalPerturbationProgram] = Field(default_factory=list)
    generated_metabolic_clock_programs: list[GeneratedMetabolicClockProgram] = Field(default_factory=list)
    generated_car_gmp_candidates: list[GeneratedCARGMPCandidate] = Field(default_factory=list)
    generated_car_fc_candidates: list[GeneratedCARFcCandidate] = Field(default_factory=list)
    generated_therapeutic_candidates: list[GeneratedTherapeuticCandidate] = Field(default_factory=list)
    digital_tumor: SpatialTumorPrediction = Field(default_factory=SpatialTumorPrediction)
    closed_loop_experiments: list[ClosedLoopExperimentRecord] = Field(default_factory=list)
    real_world_data: list[RealWorldDataLink] = Field(default_factory=list)
    validation_status: PlatformValidationStatus = Field(default_factory=PlatformValidationStatus)
    genai_runs: list[GenAIExecutionRecord] = Field(default_factory=list)
    integrated_design: IntegratedDesignSnapshot = Field(default_factory=IntegratedDesignSnapshot)
    prospective_experiment: ProspectiveExperiment = Field(default_factory=ProspectiveExperiment)
    safety: SafetyProgram = Field(default_factory=SafetyProgram)
    evidence_ids: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
