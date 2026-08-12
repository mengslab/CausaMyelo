from __future__ import annotations
from pathlib import Path
import hashlib, json
import pandas as pd
from .contracts import ExperimentArm, PreregisteredPrediction, Cycle1ExperimentFreeze

DEFAULT_ARMS = [
    ExperimentArm(
        arm_id='C1-CTRL', category='control', intervention_code='REFERENCE_CULTURE',
        temporal_program='reference / no generated conditioning',
        primary_readouts=['expansion_fold','lineage_fidelity','differentiated_function'],
        secondary_readouts=['MPO_redox_state','adaptive_UPR','terminal_UPR','mitochondrial_state','lipid_state'],
        safety_readouts=['viability','clonal_dominance','manufacturing_failure']
    ),
    ExperimentArm(
        arm_id='C1-MPO', category='intervention', intervention_code='MPO_AXIS_MODULATION',
        temporal_program='prespecified early conditioning window; exact laboratory parameters are site-defined',
        primary_readouts=['expansion_fold','lineage_fidelity','differentiated_function'],
        secondary_readouts=['MPO_redox_state','adaptive_UPR','mitochondrial_state'],
        safety_readouts=['viability','terminal_UPR','manufacturing_failure']
    ),
    ExperimentArm(
        arm_id='C1-UPR', category='intervention', intervention_code='ADAPTIVE_UPR_TEMPORAL_PROGRAM',
        temporal_program='prespecified pulsatile-vs-continuous comparison; exact laboratory parameters are site-defined',
        primary_readouts=['expansion_fold','lineage_fidelity','differentiated_function'],
        secondary_readouts=['XBP1_state','PERK_ATF4_CHOP_state','ATF6_state','clock_coherence'],
        safety_readouts=['viability','terminal_UPR','manufacturing_failure']
    ),
    ExperimentArm(
        arm_id='C1-COMB', category='intervention', intervention_code='MPO_PLUS_ADAPTIVE_UPR',
        temporal_program='prespecified ordered combination; exact laboratory parameters are site-defined',
        primary_readouts=['expansion_fold','lineage_fidelity','differentiated_function'],
        secondary_readouts=['MPO_redox_state','XBP1_state','mitochondrial_state','lipid_state'],
        safety_readouts=['viability','terminal_UPR','clonal_dominance']
    ),
    ExperimentArm(
        arm_id='C1-CAR', category='car_gmp', intervention_code='CAR_GMP_REFERENCE', car_code='CAR_REFERENCE',
        temporal_program='reference CAR-GMP manufacturing trajectory',
        primary_readouts=['manufacturing_fitness','differentiated_function','antigen_specific_phagocytosis'],
        secondary_readouts=['CAR_expression','lineage_fidelity','serial_clearance'],
        safety_readouts=['viability','tonic_signaling','off_target_signal']
    ),
    ExperimentArm(
        arm_id='C1-CARCLK', category='car_gmp_plus_conditioning', intervention_code='CAR_GMP_PLUS_CLOCK', car_code='CAR_REFERENCE',
        temporal_program='CAR-GMP plus frozen metabolic-clock conditioning program; laboratory parameters are site-defined',
        primary_readouts=['manufacturing_fitness','differentiated_function','antigen_specific_phagocytosis'],
        secondary_readouts=['CAR_expression','lineage_fidelity','UPR_resilience','mitochondrial_state'],
        safety_readouts=['viability','tonic_signaling','off_target_signal','manufacturing_failure']
    ),
]

DIRECTIONAL_RATIONALE={
 'C1-CTRL':'Reference arm; no directional benefit preregistered.',
 'C1-MPO':'Hypothesis: reducing excessive MPO/redox pressure may extend proliferative competence while preserving lineage potential.',
 'C1-UPR':'Hypothesis: temporally structured adaptive UPR may outperform sustained stress signaling for preserving progenitor fitness.',
 'C1-COMB':'Hypothesis: coordinated redox and adaptive-UPR control may produce a broader resilience window than either axis alone.',
 'C1-CAR':'Reference CAR-GMP manufacturing/function benchmark.',
 'C1-CARCLK':'Hypothesis: upstream metabolic/UPR conditioning improves CAR-GMP manufacturing and differentiated myeloid function without increasing liability.'
}

def _hash_bytes(b:bytes)->str:
    return hashlib.sha256(b).hexdigest()

def freeze_experiment(root: Path, model_available: bool) -> Cycle1ExperimentFreeze:
    outdir=root/'reports/v1.0/cycle1'; outdir.mkdir(parents=True,exist_ok=True)
    intdir=root/'integrations/cycle1'; intdir.mkdir(parents=True,exist_ok=True)
    predictions=[]
    for arm in DEFAULT_ARMS:
        predictions.append(PreregisteredPrediction(
            experiment_id='C1-BATCH-001', arm_id=arm.arm_id,
            prediction_status='hypothesis_only' if model_available else 'not_available',
            uncertainty_level='not_calibrated', rationale=DIRECTIONAL_RATIONALE[arm.arm_id]
        ))
    prereg={
      'cycle_id':'CYCLE1','experiment_batch_id':'C1-BATCH-001','status':('FROZEN_BEFORE_WETLAB' if model_available else 'DRAFT_AWAITING_REAL_MODEL'),
      'truthfulness':'Directional hypotheses are preregistered. Numerical intervention-effect claims require a real model trained on relevant perturbation histories and are intentionally absent here.',
      'primary_success_rule':{
         'gmp_arms':'joint improvement in expansion + lineage fidelity + downstream function relative to prespecified reference, evaluated per donor and across donors',
         'car_gmp_arms':'joint improvement in manufacturing fitness + differentiated myeloid function without increased prespecified safety liability'
      },
      'negative_result_policy':'All negative, no-effect, failed-assay, toxicity, off-target and manufacturing-failure outcomes must be ingested; failed rows are never silently dropped.',
      'analysis_order':['data/model freeze','preregistration/experiment freeze','wet-lab execution','QC','result ingestion','uncertainty evaluation','posterior update','evidence-ledger update'],
      'arms':[a.model_dump() for a in DEFAULT_ARMS],
      'predictions':[p.model_dump() for p in predictions],
    }
    prereg_path=outdir/'cycle1_preregistration.json'; prereg_path.write_text(json.dumps(prereg,indent=2))
    lims_rows=[]
    for a in DEFAULT_ARMS:
        lims_rows.append({
          'cycle_id':'CYCLE1','experiment_id':'C1-BATCH-001','arm_id':a.arm_id,'category':a.category,
          'intervention_code':a.intervention_code,'car_code':a.car_code or '',
          'temporal_program':a.temporal_program,'donor_id':'TO_BE_ASSIGNED','status':('FROZEN_AWAITING_EXECUTION' if model_available else 'DRAFT_AWAITING_MODEL')
        })
    lims_path=intdir/'cycle1_lims_experiment_contract.csv'; pd.DataFrame(lims_rows).to_csv(lims_path,index=False)
    eln={'cycle_id':'CYCLE1','experiment_id':'C1-BATCH-001','preregistration_ref':str(prereg_path.relative_to(root)),
         'lims_contract_ref':str(lims_path.relative_to(root)),'arms':[a.model_dump() for a in DEFAULT_ARMS],
         'result_schema_ref':'data/real/cycle1/results/cycle1_results.template.csv'}
    eln_path=intdir/'cycle1_eln_manifest.json'; eln_path.write_text(json.dumps(eln,indent=2))
    freeze_material=json.dumps({'prereg':prereg,'lims':lims_rows,'eln':eln},sort_keys=True,separators=(',',':')).encode()
    freeze_sha=_hash_bytes(freeze_material)
    freeze={
      'cycle_id':'CYCLE1','experiment_batch_id':'C1-BATCH-001','preregistration_ref':str(prereg_path.relative_to(root)),
      'lims_ref':str(lims_path.relative_to(root)),'eln_ref':str(eln_path.relative_to(root)),
      'experiment_freeze_sha256':(freeze_sha if model_available else None),'draft_sha256':freeze_sha,'frozen_before_results':bool(model_available)
    }
    (outdir/'cycle1_experiment_freeze.json').write_text(json.dumps(freeze,indent=2))
    return Cycle1ExperimentFreeze(cycle_id='CYCLE1',experiment_batch_id='C1-BATCH-001',arms=DEFAULT_ARMS,predictions=predictions,
        preregistration_path=str(prereg_path.relative_to(root)), experiment_contract_path=str(lims_path.relative_to(root)),
        eln_manifest_path=str(eln_path.relative_to(root)),sha256=freeze_sha,frozen_at='2026-08-12')
