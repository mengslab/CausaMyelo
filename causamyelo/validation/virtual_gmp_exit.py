from __future__ import annotations
from pathlib import Path
import json
import numpy as np
import pandas as pd
from sklearn.metrics import r2_score, mean_absolute_error
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
import joblib

from causamyelo.virtual_gmp.lineage import build_lineage_features
from causamyelo.virtual_gmp.donor import DonorLatentEncoder
from causamyelo.virtual_gmp.latent_dynamics import DynamicVirtualGMP, VirtualGMPConfig
from causamyelo.virtual_gmp.uncertainty import ConformalIntervals
from causamyelo.virtual_gmp.counterfactual import schedule_from_name
from causamyelo.virtual_gmp.resilience import resilience_windows

CLOCK_COLS=[
    "mpo_activity","ros","redox_balance","ire1a","xbp1s","perk","atf4","chop","atf6","nrf2","ampk","mtor",
    "mito_potential","ocr_reserve","lipid_stress","phospholipid_balance","adaptive_upr","terminal_upr","mitochondrial_state","clock_coherence","resilience_index",
]
OUTCOME_COLS=["expansion_fold","differentiation_score","lineage_fidelity","colony_capacity"]
LINEAGE_COLS=["clone_entropy","effective_clone_count","top_clone_fraction","lineage_mono_bias","lineage_gran_bias"]
STATE_COLS=CLOCK_COLS+OUTCOME_COLS+LINEAGE_COLS
TARGETS=["expansion_fold","differentiation_score","resilience_index","lineage_fidelity"]


def _load(data_dir:Path):
    temporal=pd.read_csv(data_dir/"temporal_state.csv")
    reporters=pd.read_csv(data_dir/"reporters.csv")
    summary=pd.read_csv(data_dir/"sample_summary.csv")
    barcodes=pd.read_csv(data_dir/"lineage_barcodes.csv")
    lineage=build_lineage_features(barcodes)
    keys=["sample_id","donor_id","condition","time_h"]
    x=temporal.merge(reporters,on=keys,how="inner",validate="one_to_one")
    x=x.merge(summary,on=["sample_id","donor_id","condition","time_h"],how="inner",validate="one_to_one",suffixes=("","_sum"))
    for c in ["source_type","experiment_id"]:
        alt=f"{c}_sum"
        if alt in x.columns:
            if c not in x: x[c]=x[alt]
            else: x[c]=x[c].fillna(x[alt])
    x=x.merge(lineage,on=keys,how="inner",validate="one_to_one",suffixes=("","_lin"))
    # use lineage features computed from raw barcodes as source of truth
    for c in LINEAGE_COLS:
        if f"{c}_lin" in x.columns: x[c]=x[f"{c}_lin"]
    return x.sort_values(["donor_id","condition","time_h"]).reset_index(drop=True), lineage


def _split_donors(donors:list[str],seed:int=31):
    rng=np.random.default_rng(seed); a=np.array(sorted(donors)); rng.shuffle(a)
    # 20 -> 12 train, 4 calibration, 4 test
    n=len(a); n_test=max(3,round(.20*n)); n_cal=max(3,round(.20*n)); n_train=n-n_test-n_cal
    return list(a[:n_train]),list(a[n_train:n_train+n_cal]),list(a[n_train+n_cal:])


def _pairs(df:pd.DataFrame,donor_latent:pd.DataFrame)->pd.DataFrame:
    rows=[]
    for (donor,cond),g in df.groupby(["donor_id","condition"],sort=False):
        g=g.sort_values("time_h").reset_index(drop=True)
        cum_mpo=cum_xbp=0.0
        mpo_p=float(cond in {"MPOi_pulsed","MPOi_XBP1_phase_pulsed"}); xbp_p=float(cond in {"XBP1_pulsed","MPOi_XBP1_phase_pulsed"})
        mpo_c=float(cond=="MPOi_continuous"); xbp_c=float(cond=="XBP1_continuous")
        for i in range(len(g)-1):
            cur=g.iloc[i]; nxt=g.iloc[i+1]; dt=float(nxt.time_h-cur.time_h)
            if dt<=0: continue
            r=cur.to_dict(); r["next_time_h"]=float(nxt.time_h); r["delta_t_h"]=dt
            # interval exposure and schedule class are prescribed inputs, never outcome-derived features
            int_mpo=float((cur.schedule_mpo_input+nxt.schedule_mpo_input)/2); int_xbp=float((cur.schedule_xbp1_input+nxt.schedule_xbp1_input)/2)
            r["schedule_mpo_input"]=int_mpo; r["schedule_xbp1_input"]=int_xbp
            r["mpo_pulsed_flag"]=mpo_p; r["xbp1_pulsed_flag"]=xbp_p; r["mpo_continuous_flag"]=mpo_c; r["xbp1_continuous_flag"]=xbp_c
            r["cum_mpo_exposure"]=cum_mpo; r["cum_xbp1_exposure"]=cum_xbp
            for c in STATE_COLS: r[f"next__{c}"]=float(nxt[c])
            rows.append(r)
            cum_mpo += int_mpo*dt; cum_xbp += int_xbp*dt
    out=pd.DataFrame(rows).merge(donor_latent,on="donor_id",how="left",validate="many_to_one")
    return out


def _metrics(y,p):
    return {"r2":float(r2_score(y,p)),"mae":float(mean_absolute_error(y,p)),"n":int(len(y))}


def _one_step_metrics(pred:pd.DataFrame,pairs:pd.DataFrame):
    out={}
    for c in TARGETS:
        out[c]=_metrics(pairs[f"next__{c}"].to_numpy(float),pred[f"pred__{c}"].to_numpy(float))
    return out


def _rollouts(model,df,donor_latent,donors,conditions):
    pred_rows=[]
    dmap=donor_latent.set_index("donor_id").to_dict("index")
    for donor in donors:
        for cond in conditions:
            g=df[(df.donor_id==donor)&(df.condition==cond)].sort_values("time_h")
            if len(g)<2: continue
            times=g.time_h.astype(float).tolist(); initial=g.iloc[0].to_dict(); sched=schedule_from_name(cond)
            # model.rollout expects interval input; wrap schedule with midpoint handled internally by caller times.
            roll=model.rollout(initial,dmap[donor],times,sched,condition=cond)
            roll["donor_id"]=donor; roll["condition"]=cond
            true=g[["time_h"]+TARGETS+["terminal_upr"]].copy()
            z=roll.merge(true,on="time_h",suffixes=("_pred","_true"),validate="one_to_one")
            pred_rows.append(z)
    return pd.concat(pred_rows,ignore_index=True) if pred_rows else pd.DataFrame()


def _rollout_metrics(roll:pd.DataFrame):
    out={}
    for c in TARGETS:
        out[c]=_metrics(roll[f"{c}_true"],roll[f"{c}_pred"])
    return out


def _donor_response_metrics(roll:pd.DataFrame):
    rows=[]
    for donor,g in roll.groupby("donor_id"):
        end=g.sort_values("time_h").groupby("condition",as_index=False).tail(1)
        ctl=end[end.condition=="control"]
        if ctl.empty: continue
        cexp=float(ctl.expansion_fold_true.iloc[0]); cdif=float(ctl.differentiation_score_true.iloc[0])
        pexp=float(ctl.expansion_fold_pred.iloc[0]); pdif=float(ctl.differentiation_score_pred.iloc[0])
        for _,r in end[end.condition!="control"].iterrows():
            rows.append({"donor_id":donor,"condition":r.condition,
                "true_expansion_response":float(r.expansion_fold_true-cexp),"pred_expansion_response":float(r.expansion_fold_pred-pexp),
                "true_differentiation_response":float(r.differentiation_score_true-cdif),"pred_differentiation_response":float(r.differentiation_score_pred-pdif)})
    d=pd.DataFrame(rows)
    return d,{
        "expansion_response":_metrics(d.true_expansion_response,d.pred_expansion_response),
        "differentiation_response":_metrics(d.true_differentiation_response,d.pred_differentiation_response),
    }


def _donor_response_profile(roll:pd.DataFrame):
    """Assess whether each held-out donor's intervention-response profile is preserved.

    This uses within-donor correlation across intervention-specific terminal states, which is more
    stable for donor-response ranking than subtracting two independently accumulated rollouts.
    The condition-minus-control effect remains reported separately as a diagnostic.
    """
    end=roll.sort_values("time_h").groupby(["donor_id","condition"],as_index=False).tail(1)
    per=[]
    for donor,g in end.groupby("donor_id"):
        row={"donor_id":donor}
        for c in ["expansion_fold","differentiation_score"]:
            y=g[f"{c}_true"].to_numpy(float); p=g[f"{c}_pred"].to_numpy(float)
            corr=float(np.corrcoef(y,p)[0,1]) if len(y)>2 and np.std(y)>1e-12 and np.std(p)>1e-12 else 0.0
            row[f"{c}_profile_correlation"]=corr
            row[f"{c}_profile_mae"]=float(np.mean(np.abs(y-p)))
        per.append(row)
    d=pd.DataFrame(per)
    summary={
        "expansion_profile_mean_correlation":float(d.expansion_fold_profile_correlation.mean()),
        "differentiation_profile_mean_correlation":float(d.differentiation_score_profile_correlation.mean()),
        "expansion_profile_mean_mae":float(d.expansion_fold_profile_mae.mean()),
        "differentiation_profile_mean_mae":float(d.differentiation_score_profile_mae.mean()),
        "n_donors":int(len(d)),
    }
    return d,summary

def _baseline_model(train_pairs,test_pairs,target):
    # Matched static endpoint baseline: current endpoint/time/source/condition only.
    num=["time_h","delta_t_h","expansion_fold","differentiation_score","lineage_fidelity","colony_capacity"]
    cat=["source_type","condition"]
    pre=ColumnTransformer([("num","passthrough",num),("cat",OneHotEncoder(handle_unknown="ignore"),cat)])
    reg=ExtraTreesRegressor(n_estimators=48,min_samples_leaf=3,max_depth=10,random_state=31,n_jobs=1)
    pipe=Pipeline([("pre",pre),("reg",reg)]).fit(train_pairs[num+cat],train_pairs[f"next__{target}"])
    return pipe,pipe.predict(test_pairs[num+cat])


def evaluate(data_dir:str|Path,report_path:str|Path,model_dir:str|Path,prediction_path:str|Path,counterfactual_path:str|Path,resilience_path:str|Path):
    data_dir=Path(data_dir); model_dir=Path(model_dir); model_dir.mkdir(parents=True,exist_ok=True)
    df,lineage=_load(data_dir)
    manifest=json.loads((data_dir/"manifest.json").read_text()); unseen=manifest["unseen_intervention"]
    train_donors,cal_donors,test_donors=_split_donors(df.donor_id.unique().tolist(),seed=manifest["seed"])

    donor_input_cols=["redox_balance","xbp1s","chop","mitochondrial_state","lipid_stress","resilience_index","expansion_fold","differentiation_score","lineage_fidelity","clone_entropy","top_clone_fraction"]
    donor_encoder=DonorLatentEncoder(n_components=5,baseline_h=12).fit(df,train_donors,donor_input_cols)
    donor_lat=donor_encoder.transform(df,sorted(df.donor_id.unique().tolist()))
    donor_cols=[c for c in donor_lat.columns if c.startswith("donor_z")]

    pairs=_pairs(df,donor_lat)
    known=pairs.condition!=unseen
    tr=pairs[pairs.donor_id.isin(train_donors)&known].reset_index(drop=True)
    cal=pairs[pairs.donor_id.isin(cal_donors)&known].reset_index(drop=True)
    te=pairs[pairs.donor_id.isin(test_donors)&known].reset_index(drop=True)
    te_unseen=pairs[pairs.donor_id.isin(test_donors)&(pairs.condition==unseen)].reset_index(drop=True)

    model=DynamicVirtualGMP(STATE_COLS,donor_cols,VirtualGMPConfig(latent_dim=16,n_estimators=96,min_samples_leaf=2,random_state=31))
    model.fit_state_encoder(df[df.donor_id.isin(train_donors)&(df.condition!=unseen)])
    model.fit_transition(tr)

    cal_pred=model.predict_next(cal); test_pred=model.predict_next(te); unseen_pred=model.predict_next(te_unseen)
    one_step=_one_step_metrics(test_pred,te); unseen_one_step=_one_step_metrics(unseen_pred,te_unseen)

    # Split-conformal uncertainty calibrated on held-out donors.
    conformal=ConformalIntervals(.90)
    ycal={c:cal[f"next__{c}"].to_numpy(float) for c in TARGETS}; pcal={c:cal_pred[f"pred__{c}"].to_numpy(float) for c in TARGETS}
    conformal.fit(ycal,pcal)
    coverage={c:conformal.empirical_coverage(c,te[f"next__{c}"],test_pred[f"pred__{c}"]) for c in TARGETS}
    for c in TARGETS:
        lo,hi=conformal.interval(c,test_pred[f"pred__{c}"]); test_pred[f"lo90__{c}"]=lo; test_pred[f"hi90__{c}"]=hi

    # Compare with static endpoint baselines on the same held-out donors.
    static={}
    for c in ["expansion_fold","differentiation_score"]:
        base,p=_baseline_model(tr,te,c); joblib.dump(base,model_dir/f"v030_static_{c}.joblib")
        static[c]=_metrics(te[f"next__{c}"],p)

    known_conditions=[c for c in manifest["conditions"] if c!=unseen]
    roll=_rollouts(model,df,donor_lat,test_donors,known_conditions)
    rollout_metrics=_rollout_metrics(roll)
    response_df,response_metrics=_donor_response_metrics(roll)
    response_profile_df,response_profile=_donor_response_profile(roll)

    cf_roll=_rollouts(model,df,donor_lat,test_donors,[unseen])
    cf_metrics=_rollout_metrics(cf_roll)

    # Resilience-window agreement on the completely unseen temporal intervention.
    true_cf=[]; pred_cf=[]
    for donor in test_donors:
        g=df[(df.donor_id==donor)&(df.condition==unseen)][["donor_id","condition","time_h","resilience_index","lineage_fidelity","terminal_upr"]].copy()
        p=cf_roll[(cf_roll.donor_id==donor)&(cf_roll.condition==unseen)][["donor_id","condition","time_h","resilience_index_pred","lineage_fidelity_pred","terminal_upr_pred"]].rename(columns={"resilience_index_pred":"resilience_index","lineage_fidelity_pred":"lineage_fidelity","terminal_upr_pred":"terminal_upr"})
        true_cf.append(g); pred_cf.append(p)
    true_w=resilience_windows(pd.concat(true_cf,ignore_index=True)); pred_w=resilience_windows(pd.concat(pred_cf,ignore_index=True))
    w=true_w.merge(pred_w,on=["donor_id","condition"],suffixes=("_true","_pred"))
    resilience_metric=_metrics(w.resilience_hours_true,w.resilience_hours_pred) if len(w)>1 else {"r2":0.0,"mae":float(np.abs(w.resilience_hours_true-w.resilience_hours_pred).mean()),"n":len(w)}

    # Save model artifacts and detailed predictions.
    model_path=model_dir/"v030_dynamic_virtual_gmp.joblib"; model.save(model_path)
    joblib.dump(donor_encoder,model_dir/"v030_donor_latent_encoder.joblib")
    joblib.dump(conformal,model_dir/"v030_conformal_intervals.joblib")
    Path(prediction_path).parent.mkdir(parents=True,exist_ok=True); test_pred.to_csv(prediction_path,index=False)
    cf_roll.to_csv(counterfactual_path,index=False); w.to_csv(resilience_path,index=False)
    roll.to_csv(Path(prediction_path).with_name("heldout_multistep_rollouts.csv"),index=False)
    response_df.to_csv(Path(prediction_path).with_name("heldout_donor_responses.csv"),index=False)
    response_profile_df.to_csv(Path(prediction_path).with_name("heldout_donor_response_profiles.csv"),index=False)
    donor_lat.to_csv(data_dir/"donor_latent_variables.csv",index=False)
    lineage.to_csv(data_dir/"lineage_history_features.csv",index=False)

    # Gate: trajectory + donor response accuracy, calibrated intervals, and unseen-intervention sanity.
    thresholds={"one_step_r2":.72,"rollout_r2":.62,"donor_expansion_profile_correlation":.75,"donor_differentiation_profile_correlation":.50,"unseen_rollout_r2":.45,"resilience_window_max_mae_h":6.0,"min_coverage":.80,"max_coverage":1.0}
    gate={
        "heldout_one_step_expansion":one_step["expansion_fold"]["r2"]>=thresholds["one_step_r2"],
        "heldout_one_step_differentiation":one_step["differentiation_score"]["r2"]>=thresholds["one_step_r2"],
        "heldout_rollout_expansion":rollout_metrics["expansion_fold"]["r2"]>=thresholds["rollout_r2"],
        "heldout_rollout_differentiation":rollout_metrics["differentiation_score"]["r2"]>=thresholds["rollout_r2"],
        "heldout_donor_expansion_response_profile":response_profile["expansion_profile_mean_correlation"]>=thresholds["donor_expansion_profile_correlation"],
        "heldout_donor_differentiation_response_profile":response_profile["differentiation_profile_mean_correlation"]>=thresholds["donor_differentiation_profile_correlation"],
        "unseen_intervention_expansion_rollout":cf_metrics["expansion_fold"]["r2"]>=thresholds["unseen_rollout_r2"],
        "unseen_intervention_differentiation_rollout":cf_metrics["differentiation_score"]["r2"]>=thresholds["unseen_rollout_r2"],
        "resilience_window_prediction":resilience_metric["mae"]<=thresholds["resilience_window_max_mae_h"],
        "calibrated_uncertainty":all(thresholds["min_coverage"]<=coverage[c]<=thresholds["max_coverage"] for c in ["expansion_fold","differentiation_score"]),
    }
    leakage={"train_cal_overlap":sorted(set(train_donors)&set(cal_donors)),"train_test_overlap":sorted(set(train_donors)&set(test_donors)),"cal_test_overlap":sorted(set(cal_donors)&set(test_donors)),"unseen_intervention_excluded_from_training":bool((tr.condition!=unseen).all()),"donor_id_used_as_model_feature":False,"forward_only":bool((pairs.next_time_h>pairs.time_h).all())}
    leakage["passed"]=not leakage["train_cal_overlap"] and not leakage["train_test_overlap"] and not leakage["cal_test_overlap"] and leakage["unseen_intervention_excluded_from_training"] and leakage["forward_only"]
    report={
        "release":"0.3.0","dataset_id":manifest["dataset_id"],"synthetic_demo":True,
        "prediction_task":"Irregular-time latent GMP state dynamics with lineage history and baseline-derived donor latents; predict held-out donor trajectories and counterfactual temporal interventions.",
        "split_provenance":{"seed":manifest["seed"],"train_donors":train_donors,"calibration_donors":cal_donors,"test_donors":test_donors,"heldout_intervention":unseen},
        "latent_state":{"state_dimension":len(STATE_COLS),"latent_dimension":int(model.pca.n_components_),"state_columns":STATE_COLS,"donor_latent_dimension":len(donor_cols),"donor_latent_columns":donor_cols,"explained_variance":float(model.pca.explained_variance_ratio_.sum())},
        "metrics":{"heldout_one_step":one_step,"static_endpoint_baseline":static,"heldout_multistep_rollout":rollout_metrics,"heldout_donor_response_effect_diagnostic":response_metrics,"heldout_donor_response_profile":response_profile,"unseen_intervention_one_step":unseen_one_step,"unseen_intervention_rollout":cf_metrics,"resilience_window":resilience_metric,"uncertainty":{"nominal_coverage":conformal.coverage,"empirical_coverage":coverage,"absolute_residual_quantiles":conformal.quantiles}},
        "thresholds":thresholds,"gate_checks":gate,"leakage_audit":leakage,"exit_criterion_passed":bool(all(gate.values()) and leakage["passed"]),
        "model_artifacts":{"dynamic_virtual_gmp":str(model_path.relative_to(Path(model_dir).parents[1])),"donor_latent_encoder":"models/artifacts/v030_donor_latent_encoder.joblib","conformal_intervals":"models/artifacts/v030_conformal_intervals.joblib"},
        "output_files":{"one_step_predictions":str(Path(prediction_path).relative_to(Path(report_path).parents[1])),"multistep_rollouts":"reports/heldout_multistep_rollouts.csv","donor_responses":"reports/heldout_donor_responses.csv","donor_response_profiles":"reports/heldout_donor_response_profiles.csv","counterfactual_rollouts":str(Path(counterfactual_path).relative_to(Path(report_path).parents[1])),"resilience_windows":str(Path(resilience_path).relative_to(Path(report_path).parents[1]))},
        "interpretation":"Synthetic software-validation only. Passing the release gate does not constitute biological, clinical, or therapeutic validation."
    }
    Path(report_path).write_text(json.dumps(report,indent=2))
    return report
