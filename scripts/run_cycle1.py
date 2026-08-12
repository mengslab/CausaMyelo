from __future__ import annotations
from pathlib import Path
import argparse, copy, datetime, hashlib, json
import pandas as pd
from causamyelo.cycle1.ingest import validate_longitudinal_gmp, validate_results, sha256_file
from causamyelo.cycle1.model import fit_temporal_model
from causamyelo.cycle1.experiment import freeze_experiment
from causamyelo.cycle1.results import ingest_cycle1_results, calibrate_from_preregistered_predictions

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports/v1.0/cycle1'
BASE=ROOT/'configs/evidence_bundle_v1.0.0.json'
RUNTIME=OUT/'evidence_bundle_cycle1_runtime.json'

def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()

def write_json(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True); path.write_text(json.dumps(obj,indent=2,allow_nan=False))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--gmp-data',default='data/real/cycle1/input/gmp_longitudinal.csv')
    ap.add_argument('--results',default='data/real/cycle1/results/cycle1_results.csv')
    args=ap.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    gmp_path=Path(args.gmp_data); gmp_path=gmp_path if gmp_path.is_absolute() else ROOT/gmp_path
    results_path=Path(args.results); results_path=results_path if results_path.is_absolute() else ROOT/results_path
    evidence=json.loads(BASE.read_text())
    notes=[]; data_ingested=False; model_frozen=False; prereg_frozen=False; results_ingested=False; failures_complete=False; calibrated=False
    model_freeze_sha=None; exp_freeze_sha=None

    # Always register the primary public biological reference as reference metadata only.
    source_reg=json.loads((ROOT/'data/real/cycle1/public_reference/source_registry.json').read_text())
    write_json(OUT/'cycle1_public_reference_registry.json',source_reg)

    if gmp_path.exists():
        try:
            df,meta=validate_longitudinal_gmp(gmp_path)
            data_ingested=True
            data_freeze={
                'cycle_id':'CYCLE1','dataset_id':'CYCLE1-REAL-GMP-LONGITUDINAL','source_path':str(gmp_path.relative_to(ROOT)) if gmp_path.is_relative_to(ROOT) else str(gmp_path),
                'sha256':meta['sha256'],'synthetic':False,'donors':meta['donors'],'n_rows':meta['n_rows'],
                'time_min_h':meta['time_min_h'],'time_max_h':meta['time_max_h'],'longitudinal':meta['longitudinal'],
                'required_columns_present':True,'frozen_at':now()
            }
            write_json(OUT/'cycle1_data_freeze.json',data_freeze)
            evidence['real_data_assets']=[a for a in evidence['real_data_assets'] if a.get('asset_id')!='CYCLE1-REAL-GMP-LONGITUDINAL']
            evidence['real_data_assets'].append({
              'asset_id':'CYCLE1-REAL-GMP-LONGITUDINAL','domain':'gmp_longitudinal','title':'Cycle 1 real longitudinal GMP measurement matrix',
              'source_type':'local_file','synthetic':False,'local_path':data_freeze['source_path'],'sha256':meta['sha256'],
              'lab_id':str(df['lab_id'].dropna().astype(str).iloc[0]) if 'lab_id' in df and df['lab_id'].notna().any() else 'CYCLE1-LAB',
              'cohort_id':str(df['cohort_id'].dropna().astype(str).iloc[0]) if 'cohort_id' in df and df['cohort_id'].notna().any() else 'CYCLE1-COHORT',
              'status':'ingested','notes':'Real local file validated against the Cycle 1 longitudinal contract and frozen by SHA-256.'
            })
            fit=fit_temporal_model(df,ROOT/'models/artifacts/cycle1_real_gmp_temporal.joblib')
            model_frozen=True; model_freeze_sha=fit.artifact_sha256
            model_report={
              'cycle_id':'CYCLE1','model_id':'CYCLE1-REAL-GMP-TEMPORAL','synthetic':False,
              'dataset_sha256':meta['sha256'],'artifact_ref':str(fit.artifact_path.relative_to(ROOT)),'model_freeze_sha256':fit.artifact_sha256,
              'train_donors':fit.train_donors,'calibration_donors':fit.calibration_donors,'test_donors':fit.test_donors,
              'feature_columns':fit.feature_columns,'targets':['future_expansion_fold','future_lineage_fidelity'],
              'metrics':fit.metrics,'internal_calibration':fit.calibration,
              'truthfulness':'This is a real-data model freeze if and only if the input matrix is a genuine laboratory measurement file. It is not prospective intervention validation.'
            }
            write_json(OUT/'cycle1_model_freeze.json',model_report)
            # Add real retrospective donor-holdout temporal evidence only if it crosses conservative minimums.
            vals=[]
            for k,v in fit.metrics.items():
                if pd.notna(v['r2']): vals.append(v['r2'])
            primary=min(vals) if vals else float('-inf')
            passed=bool(vals and primary>=0.25)
            evidence['model_validations']=[x for x in evidence['model_validations'] if x.get('evidence_id')!='CYCLE1-REAL-TEMPORAL-HOLDOUT']
            evidence['model_validations'].append({
              'evidence_id':'CYCLE1-REAL-TEMPORAL-HOLDOUT','task':'temporal_metabolic','synthetic':False,'prospective':False,'external':False,
              'dataset_ids':['CYCLE1-REAL-GMP-LONGITUDINAL'],'train_donors':fit.train_donors,'test_donors':fit.test_donors,
              'primary_metric':'minimum_r2_across_future_expansion_and_lineage','primary_value':float(primary if primary != float('-inf') else -999.0),
              'baseline_value':None,'threshold':0.25,'passed':passed,'model_freeze_sha256':fit.artifact_sha256,
              'report_ref':'reports/v1.0/cycle1/cycle1_model_freeze.json',
              'notes':'Real retrospective donor holdout. Not a prospective intervention result.'
            })
            fit.temporal_pairs.to_csv(OUT/'cycle1_temporal_pairs.csv',index=False)
        except Exception as e:
            notes.append(f'Real GMP file was present but could not be frozen: {e}')
            write_json(OUT/'cycle1_data_error.json',{'error':str(e),'source':str(gmp_path),'at':now()})
    else:
        notes.append(f"Verified real GMP-state reference {source_reg.get('geo_accession','GSE150344')} is registered, but it is not a longitudinal time-course dataset.")
        notes.append('No real longitudinal GMP measurement matrix is present at data/real/cycle1/input/gmp_longitudinal.csv.')

    exp=freeze_experiment(ROOT,model_available=model_frozen)
    exp_record=json.loads((OUT/'cycle1_experiment_freeze.json').read_text())
    prereg_frozen=bool(exp_record.get('frozen_before_results'))
    exp_freeze_sha=exp_record.get('experiment_freeze_sha256')

    result_summary=None; cal_report=None
    if results_path.exists():
        if not prereg_frozen:
            notes.append('A results file is present, but it is not ingested because a real model/preregistration freeze has not occurred first.')
            write_json(OUT/'cycle1_result_error.json',{'error':'results_before_real_model_and_experiment_freeze','source':str(results_path),'at':now()})
        else:
            result_summary=ingest_cycle1_results(ROOT,results_path); results_ingested=True; failures_complete=bool(result_summary['all_outcomes_accounted_for'])
            rdf=validate_results(results_path)
            cal_report=calibrate_from_preregistered_predictions(ROOT,rdf); calibrated=bool(cal_report.get('passed'))
            # Closed-loop record can only be completed when real results are ingested; otherwise running/planned.
            evidence['closed_loop_cycles']=[c for c in evidence['closed_loop_cycles'] if c.get('cycle_id')!='CYCLE1-REAL']
            evidence['closed_loop_cycles'].append({
              'cycle_id':'CYCLE1-REAL','synthetic':False,'status':'completed','model_freeze_sha256':model_freeze_sha,
              'experiment_freeze_sha256':exp_freeze_sha,'preregistration_ref':'reports/v1.0/cycle1/cycle1_preregistration.json',
              'lims_ref':'integrations/cycle1/cycle1_lims_experiment_contract.csv','eln_ref':'integrations/cycle1/cycle1_eln_manifest.json',
              'results_ref':result_summary['normalized_results_ref'],'posterior_update_ref':None,
              'negative_results_included':failures_complete,'lab_id':'CYCLE1-LAB'
            })
            neg=rdf[rdf.outcome_status.astype(str).isin({'negative','no_effect','failed_assay','toxicity','off_target','manufacturing_failure','other'})]
            for idx,row in neg.reset_index(drop=True).iterrows():
                rid=f"CYCLE1-NEG-{idx+1:03d}"
                evidence['negative_results'].append({
                  'result_id':rid,'synthetic':False,'experiment_id':str(row.experiment_id),'result_type':str(row.outcome_status),
                  'recorded':True,'report_ref':'reports/v1.0/cycle1/cycle1_negative_and_failed_results.csv','notes':str(row.get('notes','')) if pd.notna(row.get('notes',None)) else None
                })
            if calibrated:
                evidence['calibration'].append({
                  'evidence_id':'CYCLE1-REAL-CAL','synthetic':False,'nominal_coverage':0.90,'observed_coverage':float(cal_report['observed_coverage']),
                  'lower_allowed':0.85,'upper_allowed':0.95,'distribution_shift_evaluated':bool(cal_report.get('distribution_shift_evaluated')),
                  'passed':True,'report_ref':'reports/v1.0/cycle1/cycle1_uncertainty_calibration.json'
                })
    else:
        if model_frozen: notes.append('Real GMP model is frozen; Cycle 1 is awaiting execution and result ingestion from the prespecified wet-lab batch.')
        else: notes.append('Experiment packet is a draft only; it will become frozen after the real GMP/metabolic model freeze.')

    if not data_ingested:
        state='AWAITING_REAL_GMP_DATA'
    elif not results_ingested:
        state='MODEL_FROZEN_AWAITING_WETLAB'
    elif not calibrated:
        state='RESULTS_INGESTED_CALIBRATION_PENDING'
    else:
        state='CYCLE1_COMPLETED'

    status={
      'cycle_id':'CYCLE1','release_context':'1.0.0','state':state,
      'gmp_state_reference_accession':source_reg.get('geo_accession'),
      'gmp_state_reference_verified':source_reg.get('geo_status')=='verified_public',
      'gmp_state_reference_is_longitudinal':False,
      'real_longitudinal_data_ingested':data_ingested,'model_frozen':model_frozen,'preregistration_frozen':prereg_frozen,
      'wetlab_results_ingested':results_ingested,'failure_reporting_complete':failures_complete,'calibrated_uncertainty':calibrated,
      'cycle1_completed':state=='CYCLE1_COMPLETED','strict_v1_validation_earned':False,
      'model_freeze_sha256':model_freeze_sha,'experiment_freeze_sha256':exp_freeze_sha,'notes':notes,
      'truthfulness':'Cycle 1 cannot be marked completed from architecture, synthetic data, publication metadata, or unexecuted experiment contracts.'
    }
    write_json(OUT/'cycle1_status.json',status)
    evidence['generated_at']=now()
    write_json(RUNTIME,evidence)
    print(json.dumps(status,indent=2))

if __name__=='__main__': main()
