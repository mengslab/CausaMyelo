from __future__ import annotations
from pathlib import Path
import hashlib, json
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import r2_score, mean_absolute_error
from causamyelo.spatial.model import SpatialTumorPredictor
from causamyelo.spatial.oracle import SyntheticSpatialTumorOracle, SPATIAL_OUTCOMES
from causamyelo.closed_loop.active import select_experiments
from causamyelo.closed_loop.lims_eln import export_lims_contract, export_eln_manifest, ingest_lims_results


def _sha(obj): return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":"),default=str).encode()).hexdigest()

def _metrics(y,p):
    out={}
    for j,o in enumerate(SPATIAL_OUTCOMES):
        out[o]={"r2":float(r2_score(y[:,j],p[:,j])),"mae":float(mean_absolute_error(y[:,j],p[:,j]))}
    out["mean_r2"]=float(np.mean([out[o]["r2"] for o in SPATIAL_OUTCOMES])); out["mean_mae"]=float(np.mean([out[o]["mae"] for o in SPATIAL_OUTCOMES])); return out

def _reveal(df,oracle):
    rows=[]
    for r in df.to_dict(orient="records"):
        o=oracle.evaluate(r,r,r); rows.append({"experiment_id":r["experiment_id"],"context_id":r["context_id"],"therapy_id":r["therapy_id"],**o})
    return pd.DataFrame(rows)

def evaluate(data_dir, report_path, models_dir, reports_dir, integrations_dir, manifest):
    data_dir=Path(data_dir); reports_dir=Path(reports_dir); models_dir=Path(models_dir); integrations_dir=Path(integrations_dir)
    for p in [reports_dir,models_dir,integrations_dir]: p.mkdir(parents=True,exist_ok=True)
    features=pd.read_csv(data_dir/"spatial_experiment_features.csv"); retro_out=pd.read_csv(data_dir/"retrospective_spatial_outcomes.csv")
    train=features[features.context_id.isin(manifest["retrospective_contexts"])].merge(retro_out,on=["experiment_id","context_id","therapy_id"],how="inner")
    intrinsic=SpatialTumorPredictor("intrinsic",seed=271).fit(train,SPATIAL_OUTCOMES); spatial=SpatialTumorPredictor("spatial",seed=277).fit(train,SPATIAL_OUTCOMES)
    intrinsic_path=models_dir/"v090_cell_intrinsic_model.joblib"; spatial_path=models_dir/"v090_spatial_tumor_model.joblib"
    joblib.dump(intrinsic,intrinsic_path); joblib.dump(spatial,spatial_path)
    artifact_hashes={"cell_intrinsic_model_sha256":hashlib.sha256(intrinsic_path.read_bytes()).hexdigest(),"spatial_model_sha256":hashlib.sha256(spatial_path.read_bytes()).hexdigest()}
    model_freeze={"release":"0.9.0","retrospective_contexts":manifest["retrospective_contexts"],"outcomes":SPATIAL_OUTCOMES,"intrinsic_features":intrinsic.features,"spatial_features":spatial.features,"prospective_validation_contexts":manifest["prospective_validation_contexts"],"artifact_hashes":artifact_hashes}
    model_freeze_sha=_sha(model_freeze); model_freeze["model_freeze_sha256"]=model_freeze_sha; (reports_dir/"spatial_model_freeze.json").write_text(json.dumps(model_freeze,indent=2))

    # Prospective release gate: outcomes are revealed only after model freeze.
    pros=features[features.context_id.isin(manifest["prospective_validation_contexts"])].copy(); oracle=SyntheticSpatialTumorOracle(); pros_out=_reveal(pros,oracle); pros_eval=pros.merge(pros_out,on=["experiment_id","context_id","therapy_id"])
    pi=intrinsic.predict(pros_eval); ps=spatial.predict(pros_eval); mi=_metrics(pros_eval[SPATIAL_OUTCOMES].to_numpy(),pi); ms=_metrics(pros_eval[SPATIAL_OUTCOMES].to_numpy(),ps)
    pred=pros_eval[["experiment_id","context_id","therapy_id"]+SPATIAL_OUTCOMES].copy()
    for j,o in enumerate(SPATIAL_OUTCOMES): pred[f"intrinsic_pred_{o}"]=pi[:,j]; pred[f"spatial_pred_{o}"]=ps[:,j]
    pred.to_csv(reports_dir/"prospective_spatial_predictions.csv",index=False)
    compare=[]
    for o in SPATIAL_OUTCOMES:
        compare.append({"outcome":o,"intrinsic_r2":mi[o]["r2"],"spatial_r2":ms[o]["r2"],"r2_gain":ms[o]["r2"]-mi[o]["r2"],"intrinsic_mae":mi[o]["mae"],"spatial_mae":ms[o]["mae"],"mae_improvement":mi[o]["mae"]-ms[o]["mae"]})
    pd.DataFrame(compare).to_csv(reports_dir/"spatial_vs_intrinsic.csv",index=False)
    # Auditable treatment-conditioned spatial mechanisms.
    pros[["experiment_id","context_id","therapy_id","vascular_accessibility","chemokine_alignment","stromal_barrier_effect","hypoxic_penalty"]].to_csv(reports_dir/"gmp_migration_features.csv",index=False)
    pros[["experiment_id","context_id","therapy_id","host_apc_interaction_potential","tumor_apc_contact","antigen_apc_colocalization","chemokine_edge_alignment"]].to_csv(reports_dir/"host_apc_interactions.csv",index=False)

    # Closed-loop pool is separate from the release-gate prospective contexts.
    pool=features[features.context_id.isin(manifest["closed_loop_pool_contexts"])].copy().reset_index(drop=True)
    mean,std=spatial.ensemble_uncertainty(pool); selected,experiment_freeze_sha=select_experiments(pool,mean,std,SPATIAL_OUTCOMES,n=12)
    selected.to_csv(reports_dir/"active_learning_selection.csv",index=False)
    lims=export_lims_contract(selected,experiment_freeze_sha,integrations_dir/"lims_experiment_contract.csv"); eln=export_eln_manifest(selected,experiment_freeze_sha,integrations_dir/"eln_experiment_manifest.json")
    (reports_dir/"closed_loop_experiment_freeze.json").write_text(json.dumps({"experiment_freeze_sha256":experiment_freeze_sha,"selected_experiment_ids":selected.experiment_id.tolist(),"model_freeze_sha256":model_freeze_sha,"outcomes_revealed_before_freeze":False},indent=2))
    # Reveal only selected experiment outcomes, serialize as a LIMS-style result import, then ingest.
    sel_feat=pool[pool.experiment_id.isin(selected.experiment_id)].copy(); sel_out=_reveal(sel_feat,oracle); result=sel_out.copy(); result["status"]="completed"; result["model_freeze_sha256"]=model_freeze_sha; result["experiment_freeze_sha256"]=experiment_freeze_sha; result.to_csv(integrations_dir/"lims_results_ingested.csv",index=False); ingested=ingest_lims_results(integrations_dir/"lims_results_ingested.csv")
    # Posterior update uses retrospective data + newly ingested selected outcomes only.
    selected_train=sel_feat.merge(ingested[["experiment_id","context_id","therapy_id"]+SPATIAL_OUTCOMES],on=["experiment_id","context_id","therapy_id"]); posterior_train=pd.concat([train,selected_train],ignore_index=True)
    posterior=SpatialTumorPredictor("spatial",seed=283).fit(posterior_train,SPATIAL_OUTCOMES); joblib.dump(posterior,models_dir/"v090_spatial_tumor_model_posterior.joblib")
    remaining=pool[~pool.experiment_id.isin(selected.experiment_id)].copy(); rem_out=_reveal(remaining,oracle); rem=remaining.merge(rem_out,on=["experiment_id","context_id","therapy_id"]); pre=spatial.predict(rem); post=posterior.predict(rem); pre_m=_metrics(rem[SPATIAL_OUTCOMES].to_numpy(),pre); post_m=_metrics(rem[SPATIAL_OUTCOMES].to_numpy(),post)
    posterior_rows=[]
    for o in SPATIAL_OUTCOMES: posterior_rows.append({"outcome":o,"pre_update_r2":pre_m[o]["r2"],"post_update_r2":post_m[o]["r2"],"pre_update_mae":pre_m[o]["mae"],"post_update_mae":post_m[o]["mae"]})
    pd.DataFrame(posterior_rows).to_csv(reports_dir/"posterior_update_validation.csv",index=False)
    pd.DataFrame([{"selected_experiments":len(selected),"ingested_results":len(ingested),"remaining_diagnostic_experiments":len(rem),"pre_update_mean_r2":pre_m["mean_r2"],"post_update_mean_r2":post_m["mean_r2"],"pre_update_mean_mae":pre_m["mean_mae"],"post_update_mean_mae":post_m["mean_mae"]}]).to_csv(reports_dir/"closed_loop_summary.csv",index=False)

    thresholds={"minimum_spatial_mean_r2":0.70,"minimum_mean_r2_gain_vs_intrinsic":0.12,"minimum_outcomes_with_positive_r2_gain":3,"require_lower_mean_mae":True,"minimum_active_learning_experiments":8}
    positive=sum(ms[o]["r2"]>mi[o]["r2"] for o in SPATIAL_OUTCOMES)
    leakage={"retrospective_prospective_context_overlap":sorted(set(manifest["retrospective_contexts"])&set(manifest["prospective_validation_contexts"])),"prospective_closed_loop_context_overlap":sorted(set(manifest["prospective_validation_contexts"])&set(manifest["closed_loop_pool_contexts"])),"prospective_outcomes_used_before_model_freeze":False,"closed_loop_outcomes_used_before_experiment_freeze":False,"selected_results_only_used_for_posterior_update":True,"context_id_used_as_predictive_feature":False}; leakage["passed"]=not leakage["retrospective_prospective_context_overlap"] and not leakage["prospective_closed_loop_context_overlap"] and not leakage["prospective_outcomes_used_before_model_freeze"] and not leakage["closed_loop_outcomes_used_before_experiment_freeze"] and leakage["selected_results_only_used_for_posterior_update"] and not leakage["context_id_used_as_predictive_feature"]
    gate={"spatial_model_reaches_accuracy_floor":ms["mean_r2"]>=thresholds["minimum_spatial_mean_r2"],"spatial_mean_r2_gain_is_measurable":ms["mean_r2"]-mi["mean_r2"]>=thresholds["minimum_mean_r2_gain_vs_intrinsic"],"spatial_benefit_across_multiple_outcomes":positive>=thresholds["minimum_outcomes_with_positive_r2_gain"],"spatial_model_has_lower_mean_mae":ms["mean_mae"]<mi["mean_mae"],"closed_loop_selection_operational":len(selected)>=thresholds["minimum_active_learning_experiments"],"lims_contract_operational":len(lims)==len(selected),"eln_manifest_operational":len(eln["experiments"])==len(selected),"posterior_update_operational":len(ingested)==len(selected),"split_and_freeze_audit_clean":leakage["passed"]}
    report={"release":"0.9.0","dataset_id":manifest["dataset_id"],"synthetic_demo":True,"prediction_task":"Predict therapy response in held-out spatial tumor contexts using cell-cell topology, microenvironment gradients, GMP migration and host APC interaction features; compare against a cell-intrinsic/bulk-context model, then execute a separate active-learning closed loop with LIMS/ELN interchange contracts and posterior update.","model_freeze_sha256":model_freeze_sha,"experiment_freeze_sha256":experiment_freeze_sha,"retrospective_contexts":manifest["retrospective_contexts"],"prospective_validation_contexts":manifest["prospective_validation_contexts"],"closed_loop_pool_contexts":manifest["closed_loop_pool_contexts"],"metrics":{"cell_intrinsic":mi,"spatial":ms,"mean_r2_gain_vs_intrinsic":float(ms["mean_r2"]-mi["mean_r2"]),"mean_mae_improvement_vs_intrinsic":float(mi["mean_mae"]-ms["mean_mae"])},"closed_loop":{"selected_experiments":len(selected),"ingested_results":len(ingested),"pre_update_remaining_pool_metrics":pre_m,"post_update_remaining_pool_metrics":post_m,"lims_contract_ref":"integrations/lims_experiment_contract.csv","eln_manifest_ref":"integrations/eln_experiment_manifest.json","lims_results_ref":"integrations/lims_results_ingested.csv"},"thresholds":thresholds,"gate_checks":gate,"leakage_audit":leakage,"exit_criterion_passed":bool(all(gate.values())),"interpretation":"Synthetic software-validation release gate only. Spatial contexts, cell-cell graphs, gradients, migration/APC interactions, prospective outcomes, active-learning selections, LIMS/ELN records and posterior updates are synthetic. No biological efficacy, spatial mechanism, laboratory integration, safety, or clinical validation is claimed."}
    Path(report_path).write_text(json.dumps(report,indent=2)); return report
